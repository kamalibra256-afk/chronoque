import json
import random
import subprocess
import time
from pathlib import Path
from mutator import MUTATIONS, ROOT, backup_clean, restore_clean

GO_EXE = r"C:\Program Files\Go\bin\go.exe"
DATASET_FILE = Path("training_dataset.json!")

def run_grader() -> tuple[bool, str]:
    res = subprocess.run([GO_EXE, "test", "-v"], capture_output=True, text=True)
    output = (res.stdout + "\n" + res.stderr).strip()
    return (res.returncode == 0), output

def ai_solver_agent(broken_files: dict[str, str], test_logs: str) -> dict[str, str]:
    """
    Baseline rule/LLM solver hook:
    Replace or extend this function with an API call (e.g., Gemini, Claude, OpenAI, or local ollama)
    to let an external LLM generate patches from 'broken_files' + 'test_logs'
    """
    patched = dict(broken_files)
    for m in MUTATIONS:
        fname = m["file"]
        if fname in patched and m["broken"] in patched[fname]:
            patched[fname] = patched[fname].replace(m["broken"], m["target"], 1)
    return patched

def run_endless_training(max_episodes: int = 0):
    """Set max_episodes=0 to run endlessly ctrl+C."""
    backup_clean()
    episode = 0
    passed_count = 0
    
    try:
        while max_episodes == 0 or episode < max_episodes:
            episode += 1
            restore_clean()
            
            #Injecting random multi file bugs
            chosen = random.sample(MUTATIONS, k=random.randint(1, len(MUTATIONS)))
            applied = []
            for m in chosen:
                fpath = ROOT / m["file"]
                code = fpath.read_text(encoding="utf-8")
                if m["target"] in code:
                    fpath.write_text(code.replace(m["target"], m["broken"], 1), encoding="utf-8")
                    applied.append(m)
                    
            if not applied:
                    continue
                    
            #2. Verify baseline FAILS
            ok_before, fail_logs = run_grader()
            if ok_before:
                continue #Skip no-op mutations
            
            broken_snapshot = {
                f: (ROOT / f).read_text(encoding="utf-8")
                for f in ["store.go", "pool.go", "dispatcher.go"]
            }
            
            candidate_files = ai_solver_agent(broken_snapshot, fail_logs)
            for fname, new_code in candidate_files.items():
                (ROOT / fname).write_text(new_code, encoding="utf-8")
                
            #Grade candidate fix with real go compiler
            ok_after, pass_logs = run_grader()
            reward = 1.0 if ok_after else 0.0
            if ok_after:
                passed_count += 1
                
            #5. Append verified RLVR trajectory to JSINL dataset
            record = {
                "episode": episode,
                "injected_bugs": [m["name"] for m in applied],
                "symptoms": [m["symptom"] for m in applied],
                "fail_logs": fail_logs,
                "reward": reward,
                "pass_rate": round(passed_count /  episode, 4),
            }
            with DATASET_FILE.open("a", encoding="utf-8") as out:
                out.write(json.dumps(record) + "\n")
                
            print(
                f"[Episode {episode:03d}] Bugs={[m['name'] for m in applied]}"
                f"| Reward={reward:.1f} | Total Saved={passed_count}"
                
            )
            time.sleep(0.2)
            
    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        restore_clean()
        print(f"Clean repo restored. Verified trajectories saved to {DATASET_FILE.resolve()}")
        
if __name__ == "__main__":
    #Runs endlessly until ctrl+C! is pressed
    run_endless_training(max_episodes=0)
            
    
    
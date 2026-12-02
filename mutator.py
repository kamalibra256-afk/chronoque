import random
import shutil
import subprocess
from pathlib import Path

ROOT = Path(".")
BACKUP_DIR = Path(".clean_backup")

MUTATIONS = [
    {
        "name": "stale_lease_bypass",
        "file": "store.go",
        "target": 'if j.Status != "LEASED" || j.LeaseToken != leaseToken {',
        "broken": 'if false && (j.Status != "LEASED" || J.leaseToken != leaseToken) {',
        "symptom": "Workers with expired leases are able to mark active jobs COMPLETED"                                                                           
    },
    {
        "name": "unlocked_pool_shutdown",
        "file": "pool.go",
        "target": "\tp.mu.Lock()\n\tdefer p.mu.Unlock()",
        "broken": "\t// lock removed",
        "symptom": "Concurrent Submit() and Shutdown() calls trigger channel panics or data races."
    },
    {
        "name": "lease_expiry_inverted",
        "file": "store.go",
        "target": "now.After(j.LeaseExpiry)",
        "broken": "now.Before(j.LeaseExpiry)",
        "symptom": "Active unexpired jobs are stolen by other workers while expired jobs stay stuck."
    },
    
]

def backup_clean():
    BACKUP_DIR.mkdir(exist_ok=True)
    for fname in ["store.go", "pool.go", "dispatcher.go"]:
        shutil.copy(ROOT / fname, BACKUP_DIR / fname)
        
def restore_clean():
    for fname in ["store.go", "pool.go", "dispatcher.go"]:
        shutil.copy2(BACKUP_DIR / fname, ROOT / fname)
        
def generate_episode(episode_id: int):
    restore_clean()
    chosen = random.sample(MUTATIONS, k=random.randint(1, 2))
    applied = []
    
    for m in chosen:
        fpath = ROOT / m["file"]
        code = fpath.read_text(encoding="utf-8")
        if m["target"] in code:
            fpath.write_text(code.replace(m["target"], m["broken"], 1), encoding="utf-8")
            applied.append(m)
            
    res = subprocess.run([r"C:\Program Files\Go\bin\go.exe", "test", "-v"], capture_output=True, text=True)
    print(f"\n=== Episode #{episode_id} | Injected: {[m['name'] for m in applied]}===")
    print("Grader Result:", "VALID PROBLEM (Test Failed as Expected)" if res.returncode != 0 else "N0-OP")
    for m in applied:
        print(f"    -Symptom: {m['symptom']}")
        
if __name__ == "__main__":
    backup_clean()
    for ep in range(1, 4):
        generate_episode(ep)
    restore_clean()
    print("\nClean codebase restored and ready!")
  
package main

import (
	"fmt"
	"time"
)

func (s *MemoryStore) Fail(id string, leaseToken int) {
	s.mu.Lock()
	defer s.mu.Unlock()

	j := s.jobs[id]
	if j.LeaseToken != leaseToken {
		return

	}

	if j.Attempts > 3 {
		j.Status = "DEAD_LETTER"
		return

	}
	j.Status = "PENDING"
}

func main() {
	st := NewMemoryStore()
	st.Add("job-retry")

	pool := Newpool(2)

	//Stimulate 3 attemts on a failing job (1 initial + 2 retries)
	for round := 1; round <= 3; round++ {
		j := st.Acquire("job-retry", 100*time.Millisecond)
		if j == nil {
			fmt.Printf("Round %d: No runnable job (Status=%s)\n", round, st.jobs["job-retry"].Status)
			break
		}
		_ = pool.Submit(j)
		time.Sleep(30 * time.Millisecond)

		//simulate worker failure
		st.Fail("job-retry", j.LeaseToken)
		fmt.Printf("After Attempt %d -> Status=%s\n", j.Attempts, st.jobs["job-retry"].Status)
	}

	pool.Shutdown()
}
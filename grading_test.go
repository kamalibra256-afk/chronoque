package main

import (
	"testing"
	"time"
)

//test1:
func TestStaleLeaseRejected(t *testing.T) {
	st := NewMemoryStore()
	st.Add("job-1")
	

	workerA := st.Acquire("job-1", 20*time.Millisecond)
	time.Sleep(35 * time.Millisecond)

	workerB := st.Acquire("job-1", 100*time.Millisecond)
	if workerB == nil || workerB.LeaseToken !=2 {
		t.Fatalf("expected Worker B to acquire token 2")
}

	//Slow worker A Finishes late with old token
	err := st.Complete("job-1", workerA.LeaseToken)
	if err == nil {
	t.Fatalf("expected error for stale lease token=1, got nil ")
	}
	if st.jobs["job-1"].Status != "LEASED" {
	t.Fatalf("expected job to remain LEASED for worker B, got %s", st.jobs["job-1"].Status)
	}
}

//Test2
func TestPoolGracefulShutdownNoPanic(t *testing.T) {
	pool := Newpool(2)

	done := make(chan struct{})
	go func() {
		defer close(done)
		for i := 0; i < 50; i++ {
			_ = pool.Submit(&Job{ID: "task", LeaseToken: i})
			time.Sleep(1 * time.Millisecond)
		}
	}()

	time.Sleep(10 * time.Millisecond)
	pool.Shutdown()
	<-done
}
//Test 3
func TestRetryCountBeforeDeadLetter(t *testing.T) {
	st := NewMemoryStore()
	st.Add("job-retry")

	//with MaxRetries
	//Attempt 3 should still return to PENDNF and only and only Attempt 4 moves to DEAD_LETTER
	for attempt := 1; attempt <= 3; attempt++ {
		j := st.Acquire("job-retry", 100*time.Millisecond)
		st.Fail("job-retry", j.LeaseToken)
	}

	if st.jobs["job-retry"].Status != "PENDING" {
		t.Fatalf("expected PENDING after 3 attempts (2 retries used of 3), got %s", st.jobs["job-retry"].Status)
	}

}


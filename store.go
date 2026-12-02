package main

import (
	"fmt"
	"sync"
	"time"
)

type Job struct {
	ID             string
	Status		   string
	Attempts	   int
	LeaseToken	   int
	LeaseExpiry	   time.Time	
	
}

type MemoryStore struct {
	mu		sync.Mutex
	jobs	map[string]*Job
	nextSeq int
}

func NewMemoryStore() *MemoryStore {
	return &MemoryStore{jobs: make(map[string]*Job)}
}

func (s *MemoryStore) Add(id string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.jobs[id] = &Job{ID: id, Status: "PENDING"}
}

func (s *MemoryStore) Acquire(id string, ttl time.Duration) *Job {
	s.mu.Lock()
	defer s.mu.Unlock()

	j := s.jobs[id]
	now := time.Now()

	if j.Status == "PENDING" || (j.Status == "LEASED" && now.After(j.LeaseExpiry)) {
		s.nextSeq++
		j.Status = "LEASED"
		j.LeaseToken = s.nextSeq
		j.LeaseExpiry = now.Add(ttl)
		j.Attempts++
		cp := *j  
		return &cp
	}
	return nil
}

func (s *MemoryStore) Complete(id string, leaseToken int) error {
	s.mu.Lock()
	defer s.mu.Unlock()

	j := s.jobs[id]
	if j.Status != "LEASED" || j.LeaseToken != leaseToken {
		return fmt.Errorf("stale or invalid lease token: got %d, active %d", leaseToken, j.LeaseToken)
	}
	j.Status = "COMPLETED"
	return nil
}




package main

import (
	"fmt"
	"sync"
	"time"
)

type Pool struct {
	mu		sync.Mutex
	jobs	chan *Job
	wg		sync.WaitGroup
	closed bool
}

func Newpool(workers int) *Pool {
	p := &Pool{
		jobs: make(chan *Job, 4),
	}
	for i := 1; i <= workers; i++ {
		p.wg.Add(1)
		go p.worker(i)
	}
	return p
}

func (p *Pool) worker(id int) {
	defer p.wg.Done()
	for job := range p.jobs {
		fmt.Printf("[Worker %d] Processing %s (token=%d)\n", id, job.ID, job.LeaseToken)
		time.Sleep(20 * time.Millisecond)
	}
}

func (p *Pool) Submit(job *Job) error {
	p.mu.Lock()
	defer p.mu.Unlock()

	if p.closed {
		return fmt.Errorf("pool closed")
	}
	p.jobs <- job
	return nil
}

func (p *Pool) Shutdown() {
	p.mu.Lock()
	p.closed = true
	close(p.jobs)
	p.mu.Unlock()

	p.wg.Wait()
}


"""Per-trial active-time budget, with explicit graph-work exclusion scopes."""
from __future__ import annotations

import asyncio
from contextlib import contextmanager
from functools import wraps
import time


class GraphExecutionClock:
    def __init__(self):
        self.started = self.finished = None
        self.timeout_seconds = None
        self._pause_started = None
        self._depth = 0
        self._excluded = 0.0
        self._by_kind = {}
        self._kinds=[]
        self._segment_started=None
        self._changed = None

    def start_observation(self, started, initial_graph_seconds=0.0):
        """Standalone has per-role budgets, no outer deadline to replace."""
        if self.started is not None:
            return False
        if initial_graph_seconds<0:
            raise ValueError('negative graph initialization duration')
        self.started=started
        self._excluded+=initial_graph_seconds
        self._by_kind['maintenance']=self._by_kind.get('maintenance',0.0)+initial_graph_seconds
        return True

    @contextmanager
    def exclude(self, kind):
        entered=time.monotonic()
        outer = self._depth == 0
        if outer:
            self._pause_started = entered
        if self._kinds:
            previous=self._kinds[-1]
            self._by_kind[previous]=self._by_kind.get(previous,0.0)+entered-self._segment_started
        self._kinds.append(kind);self._segment_started=entered
        self._depth += 1
        if self._changed is not None:
            self._changed.set()
        try:
            yield
        finally:
            ended=time.monotonic()
            current=self._kinds.pop()
            self._by_kind[current]=self._by_kind.get(current,0.0)+ended-self._segment_started
            self._segment_started=ended if self._kinds else None
            self._depth -= 1
            if outer:
                elapsed = ended - self._pause_started
                self._excluded += elapsed
                self._pause_started = None
            if self._changed is not None:
                self._changed.set()

    def report(self):
        now = self.finished if self.finished is not None else time.monotonic()
        wall = max(0.0, now - self.started) if self.started is not None else 0.0
        excluded = self._excluded
        if self._pause_started is not None:
            excluded += now - self._pause_started
        kinds=dict(self._by_kind)
        if self._kinds and self._segment_started is not None:
            kind=self._kinds[-1];kinds[kind]=kinds.get(kind,0.0)+now-self._segment_started
        return {"wall_elapsed_seconds": wall, "graph_overhead_seconds": excluded,
                "task_elapsed_seconds": max(0.0, wall - excluded),
                "agent_execution_seconds": max(0.0, wall-excluded), "end_to_end_seconds": wall,
                "graph_maintenance_seconds": kinds.get('maintenance',0.0),
                "graph_retrieval_seconds": kinds.get('retrieval',0.0),
                "graph_utility_seconds": kinds.get('utility',0.0),
                "graph_overhead_by_kind": kinds,
                "task_timeout_seconds": self.timeout_seconds}

    async def run(self, operation, timeout_seconds):
        if self.started is not None:
            raise RuntimeError("a graph execution clock cannot be reused across phases")
        self.started = time.monotonic()
        self.timeout_seconds = timeout_seconds
        self._changed = asyncio.Event()

        async def watchdog():
            while True:
                self._changed.clear()
                if timeout_seconds is None:
                    await self._changed.wait()
                    continue
                remaining = timeout_seconds - self.report()["task_elapsed_seconds"]
                if remaining <= 0:
                    return
                if self._depth:
                    await self._changed.wait()
                    continue
                try:
                    await asyncio.wait_for(self._changed.wait(), remaining)
                except asyncio.TimeoutError:
                    return

        body = asyncio.ensure_future(operation)
        timer = asyncio.create_task(watchdog())
        try:
            done, _ = await asyncio.wait((body, timer), return_when=asyncio.FIRST_COMPLETED)
            if body in done:
                return await body
            body.cancel()
            await asyncio.gather(body, return_exceptions=True)
            raise asyncio.TimeoutError(f"task active-time budget exhausted ({timeout_seconds}s)")
        finally:
            for task in (body, timer):
                if not task.done():
                    task.cancel()
            await asyncio.gather(body, timer, return_exceptions=True)
            self.finished = time.monotonic()
            self._changed = None


def graph_work(kind):
    """Track the whole graph operation, including failed calls and cleanup."""
    def decorate(function):
        @wraps(function)
        async def wrapped(self, *args, **kwargs):
            with self.execution_clock.exclude(kind):
                return await function(self, *args, **kwargs)
        return wrapped
    return decorate


def graph_bookkeeping(function):
    @wraps(function)
    def wrapped(self,*args,**kwargs):
        with self.execution_clock.exclude('maintenance'):
            return function(self,*args,**kwargs)
    return wrapped

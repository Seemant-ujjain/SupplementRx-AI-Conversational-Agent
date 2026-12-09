"""Serialize local search model access across the HTTP routes."""

import threading

_search_lock = threading.Lock()


def rank(searcher, query, mode, sources, k, rerank):
    with _search_lock:
        return searcher.search(query, mode, sources, k, rerank)

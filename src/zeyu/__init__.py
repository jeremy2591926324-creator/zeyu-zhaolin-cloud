"""zeyu — public teaching edition of the Zeyu Zhaolin research method.

Modules:
    ledger     hash-chained event ledger with replay verification
    graph      research graph with enforced A/B lane isolation
    sources    source receipts and admission levels
    structures four structural patterns (minimal readable version)
    pool       local daily-bar pool: idempotent ingestion + anchors
"""
__all__ = ["ledger", "graph", "sources", "structures", "pool"]
__version__ = "0.1.0"

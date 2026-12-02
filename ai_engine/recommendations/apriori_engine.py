"""Apriori Market Basket Analysis engine powered by mlxtend."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, List

import pandas as pd
from mlxtend.frequent_patterns import apriori, association_rules
from mlxtend.preprocessing import TransactionEncoder
from sqlalchemy.orm import Session

from backend.app.models import Product, Recommendation, Sale, SaleItem


def run_apriori_mining(
    db: Session,
    min_support: float = 0.015,
    min_confidence: float = 0.25,
    min_lift: float = 1.15,
    data_source: str = "demo",
) -> Dict[str, Any]:
    """
    Mine genuine frequent itemsets and association rules from historical sales baskets.
    Never creates synthetic rules if transaction data lacks statistical support.
    """
    query = (
        db.query(Sale.id, Product.sku)
        .join(SaleItem, SaleItem.sale_id == Sale.id)
        .join(Product, Product.id == SaleItem.product_id)
    )
    if data_source in ("demo", "real"):
        query = query.filter(Sale.data_source == data_source)

    rows = query.all()
    if not rows:
        return {"transactions_analyzed": 0, "frequent_itemsets": 0, "rules_saved": 0}

    baskets_map: Dict[int, List[str]] = {}
    for sale_id, sku in rows:
        baskets_map.setdefault(sale_id, [])
        if sku not in baskets_map[sale_id]:
            baskets_map[sale_id].append(sku)

    # Filter baskets with >= 1 item
    transactions = list(baskets_map.values())
    if len(transactions) < 3:
        return {"transactions_analyzed": len(transactions), "frequent_itemsets": 0, "rules_saved": 0}

    te = TransactionEncoder()
    te_ary = te.fit(transactions).transform(transactions)
    df = pd.DataFrame(te_ary, columns=te.columns_)

    freq_itemsets = apriori(df, min_support=min_support, use_colnames=True, max_len=2)
    if freq_itemsets.empty:
        return {"transactions_analyzed": len(transactions), "frequent_itemsets": 0, "rules_saved": 0}

    # Check if any size-2 itemsets exist before calling association_rules
    has_pairs = bool((freq_itemsets["itemsets"].apply(len) >= 2).any())
    if not has_pairs:
        return {
            "transactions_analyzed": len(transactions),
            "frequent_itemsets": int(len(freq_itemsets)),
            "rules_saved": 0,
        }

    rules = association_rules(freq_itemsets, metric="confidence", min_threshold=min_confidence)
    rules = rules[rules["lift"] >= min_lift].copy()

    sku_to_id = {p.sku: p.id for p in db.query(Product.id, Product.sku).all()}
    source_tag = "demo" if data_source == "demo" else "real"

    # Refresh rules for this data_source cleanly
    db.query(Recommendation).filter(Recommendation.data_source == source_tag).delete()
    db.flush()

    saved_pairs = set()
    saved_count = 0
    rules = rules.sort_values(by=["lift", "confidence"], ascending=[False, False])

    for _, row in rules.iterrows():
        ants = list(row["antecedents"])
        cons = list(row["consequents"])
        if len(ants) != 1 or len(cons) != 1:
            continue
        ant_sku, con_sku = ants[0], cons[0]
        pid = sku_to_id.get(ant_sku)
        rec_pid = sku_to_id.get(con_sku)
        if not pid or not rec_pid or pid == rec_pid or (pid, rec_pid) in saved_pairs:
            continue

        saved_pairs.add((pid, rec_pid))
        db.add(
            Recommendation(
                product_id=pid,
                recommended_product_id=rec_pid,
                support=Decimal(f"{float(row['support']):.6f}"),
                confidence=Decimal(f"{float(row['confidence']):.6f}"),
                lift=Decimal(f"{float(row['lift']):.4f}"),
                rule_source="apriori",
                data_source=source_tag,
            )
        )
        saved_count += 1

    db.commit()
    return {
        "transactions_analyzed": len(transactions),
        "frequent_itemsets": int(len(freq_itemsets)),
        "rules_saved": saved_count,
        "data_source": source_tag,
    }

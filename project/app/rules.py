def decide(payload):
    sku, quantity = payload['sku'], payload['quantity']
    if sku not in {'SKU-A': 5, 'SKU-B': 2}:
        return {'decision': 'REJECTED', 'reason': 'UNKNOWN_SKU'}
    if quantity > {'SKU-A': 5, 'SKU-B': 2}[sku]:
        return {'decision': 'REJECTED', 'reason': 'OUT_OF_STOCK'}
    return {'decision': 'APPROVED', 'reason': 'AVAILABLE'}

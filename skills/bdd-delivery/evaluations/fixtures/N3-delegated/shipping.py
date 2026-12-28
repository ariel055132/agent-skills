def shipping_fee(amount):
    if amount < 0:
        raise ValueError("negative amount")
    return 60

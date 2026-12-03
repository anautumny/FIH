"""Fish storage capacity shared by casting and inventory UI.

Old saves may exceed capacity. Keep those catches intact and stop new casts
until selling brings storage below the limit.
"""
FISH_BAG_CAPACITY = 30


def fish_bag_full(progress):
    return len(progress.inventory_fish) >= FISH_BAG_CAPACITY


def fish_bag_usage(progress):
    return f'{len(progress.inventory_fish)}/{FISH_BAG_CAPACITY}'


def full_bag_message(progress):
    return f'Fish inventory full ({fish_bag_usage(progress)}).\nSell catches at a fish merchant.'


def stack_label(catch):
    quantity=catch.get('quantity',1)
    return (f'x{quantity}' if quantity<100 else 'x99+') if quantity>1 else ''

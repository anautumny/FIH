"""Validated economy operations; roll back mutations if persistence fails."""
import copy
from dataclasses import dataclass
from fih.fishing.rules import sale_value


@dataclass(frozen=True)
class SaleQuote:
    count: int
    gold: int
    protected_count: int
    inventory_stamp: tuple
    trophy_count: int = 0


class Economy:
    def __init__(self, data, progress, save):
        self.data, self.progress, self.save = data, progress, save

    def transaction(self, operation):
        before = copy.deepcopy(self.progress.__dict__)
        inventory = self.progress.inventory_fish
        original_catches = list(inventory)
        try:
            result = operation()
            if not self.save(self.progress):
                raise ValueError("Transaction could not be saved. Nothing was charged.")
            return result
        except Exception:
            self.progress.__dict__.clear()
            self.progress.__dict__.update(before)
            # UI selection and held items refer to individual catch objects.
            # Restore their contents in place rather than invalidating those refs.
            for original, saved in zip(original_catches, before['inventory_fish']):
                original.clear()
                original.update(saved)
            inventory[:] = original_catches
            self.progress.inventory_fish = inventory
            raise

    def equip_rod(self, rod_id):
        if rod_id is not None and rod_id not in self.progress.owned_rods:
            raise ValueError("You do not own this rod.")
        def change():
            self.progress.equipped_rod = rod_id
            return "Rod equipped." if rod_id else 'Rod put away. Equip one in your Bag before casting.'
        return self.transaction(change)

    def buy_rod(self, rod_id):
        if rod_id in self.progress.owned_rods:
            return self.equip_rod(rod_id)
        issue = self.rod_purchase_issue(rod_id)
        if issue:
            raise ValueError(issue)
        rod = self.data.rods[rod_id]
        def change():
            self.progress.gold -= rod["price_gold"]
            self.progress.owned_rods.append(rod_id)
            self.progress.equipped_rod = rod_id
            return "Rod purchased and equipped."
        return self.transaction(change)

    def rod_prerequisites(self, rod_id):
        rod = self.data.rods[rod_id]
        return tuple(sorted((other for other in self.data.rods.values()
                             if other['level_id'] == rod['level_id'] and other['obtain'] == 'shop'
                             and other['tier'] < rod['tier']), key=lambda other: other['tier']))

    def missing_rod_prerequisites(self, rod_id):
        return tuple(rod for rod in self.rod_prerequisites(rod_id)
                     if rod['id'] not in self.progress.owned_rods)

    def rod_purchase_issue(self, rod_id):
        rod = self.data.rods[rod_id]
        # Keep previously purchased rods usable, including older saves that
        # legitimately bought higher tiers before purchase order was required.
        if rod_id in self.progress.owned_rods:
            return None
        if rod['obtain'] != 'shop' or rod['level_id'] != self.progress.current_region:
            return 'This rod is not sold here.'
        missing = self.missing_rod_prerequisites(rod_id)
        if missing:
            first = missing[0]
            return f"Buy {first['name']} first ({first['price_gold']:,} G)."
        if self.progress.gold < rod['price_gold']:
            return f"Need {rod['price_gold']:,} G; you have {self.progress.gold:,} G. Sell catches to earn more."
        return None

    def bait_purchase_issue(self, bait_id, count=1):
        bait = self.data.baits[bait_id]
        level = list(self.data.levels).index(self.progress.current_region) + 1
        if type(count) is not int or count < 1:
            return "Choose a positive whole number of bait."
        if bait['available_from_level'] > level:
            return f"Unavailable: Level {bait['available_from_level']}+ shops only. This is Level {level}."
        cost = bait["price_gold"] * count
        if self.progress.gold < cost:
            return f"Need {cost:,} G for {count} {bait['name']}; you have {self.progress.gold:,} G."
        return None

    def buy_bait(self, bait_id, count=1):
        issue = self.bait_purchase_issue(bait_id, count)
        if issue:
            raise ValueError(issue)
        bait = self.data.baits[bait_id]
        cost = bait['price_gold'] * count
        def change():
            self.progress.gold -= cost
            self.progress.bait_quantities[bait_id] = self.progress.bait_quantities.get(bait_id, 0) + count
            return f"Purchased {count} {bait['name']}. Space equips bait."
        return self.transaction(change)

    def equip_bait(self, bait_id):
        if bait_id is not None and self.progress.bait_quantities.get(bait_id, 0) <= 0:
            raise ValueError("Purchase this bait first.")
        def change():
            self.progress.equipped_bait = bait_id
            return "Bait equipped." if bait_id else "Fishing without bait."
        return self.transaction(change)

    def toggle_favorite(self, index):
        if type(index) is not int or not 0 <= index < len(self.progress.inventory_fish):
            raise ValueError('Select a captured fish.')
        def change():
            catch = self.progress.inventory_fish[index]
            if catch.get('favorite', False):
                catch.pop('favorite', None)
                return 'Favorite removed.'
            catch['favorite'] = True
            return 'Favorite saved. Sell All keeps it.'
        return self.transaction(change)

    def sell_quote(self):
        catches = self.progress.inventory_fish
        if not catches:
            raise ValueError('No catches to sell.')
        eligible = [catch for catch in catches if self.data.fish[catch['fish_id']]['sellable'] and not catch.get('favorite', False)]
        if not eligible:
            if all(not self.data.fish[c['fish_id']]['sellable'] for c in catches):
                raise ValueError('Boss trophies are kept. Catch regular fish to sell.')
            if any(not self.data.fish[c['fish_id']]['sellable'] for c in catches):
                raise ValueError('All sellable catches are favorites. Boss trophies are kept.')
            raise ValueError('All catches are favorites. Unfavorite one in Inventory first.')
        value = sum(sale_value(self.data.fish[catch['fish_id']], catch['weight_kg']) for catch in eligible)
        stamp = tuple((id(catch), catch['fish_id'], catch['weight_kg'], catch.get('favorite', False),catch.get('quantity',1)) for catch in catches)
        trophies=sum(not self.data.fish[c['fish_id']]['sellable'] for c in catches)
        return SaleQuote(len(eligible), value, len(catches)-len(eligible), stamp,trophies)

    def sell_all(self, quote):
        if quote != self.sell_quote():
            raise ValueError('Inventory changed. Review Sell All again.')
        return self.sell()

    def sell(self, index=None):
        catches = self.progress.inventory_fish
        if not catches:
            raise ValueError("No fish to sell. Cast at a regular fishing spot.")
        if index is not None and (type(index) is not int or not 0 <= index < len(catches)):
            raise ValueError("Select a captured fish.")
        if index is not None and not self.data.fish[catches[index]['fish_id']]['sellable']:
            raise ValueError('Boss trophies cannot be sold.')
        if index is None:
            self.sell_quote()  # Reject an all-favorite bag without writing a save.
        def change():
            selected = [catch for catch in catches if self.data.fish[catch['fish_id']]['sellable'] and not catch.get('favorite', False)] if index is None else [catches[index]]
            value = sum(sale_value(self.data.fish[c["fish_id"]], c["weight_kg"]) for c in selected)
            if index is None:
                catches[:] = [catch for catch in catches if catch.get('favorite', False) or not self.data.fish[catch['fish_id']]['sellable']]
            else:
                catches.pop(index)
            self.progress.gold += value
            kept = f"{len(catches)} favorite{'s' if len(catches)!=1 else ''} kept." if index is None and catches else 'Index discoveries are permanent.'
            if index is None and any(not self.data.fish[c['fish_id']]['sellable'] for c in catches):
                kept=f'{len(catches)} protected catches kept.'
            return f"Sold for {value:,} G. {kept}"
        return self.transaction(change)

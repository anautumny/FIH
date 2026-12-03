"""Pure navigation helpers: connect these to your actual game state later."""
REGIONS=('Balaring Harbor','Banago Coast','Sipalay Shores','Patag Highlands','Mambulac Depths','The Abyss')
MENU=('Start Game','Level Select','Quit')
def move_selection(index,delta,count):
    if count<1: raise ValueError('count must be positive')
    return (index+delta)%count

def can_enter(index,highest_unlocked):
    """Zero-based region index, highest_unlocked is 1..6."""
    return 0<=index<len(REGIONS) and index<max(1,min(6,highest_unlocked))

def unlock_after(completed,highest_unlocked):
    """Call only after verifying complete local index and legendary capture."""
    if not 1<=completed<=5: return max(1,min(6,highest_unlocked))
    return min(6,max(highest_unlocked,completed+1))

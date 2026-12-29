"""The rooms of the trades, farms and halls as sets (RoomSets; the owner, 29 December: things stand along the walls and in straight rows, nothing is lost in the
middle, a counter is closed all round). furnish_types.py lays these over its own rooms. What each room is made of follows what such a room had: a barn its
bays, threshing floor and stalls; a farmer's hall its fire, long board, dresser and spinning wheel; a great hall its dais, long tables and buttery."""


def L(side, *tags, **k):
    return {'op': 'line', 'side': side, 'tags': list(tags), 'again': True, **k}


def once(side, *tags, **k):
    return {'op': 'line', 'side': side, 'tags': list(tags), **k}


def G(tag, **k):
    return {'op': 'grid', 'tag': tag, **k}


def E(*tags, **k):
    return {'op': 'edge', 'tags': list(tags), **k}


def O(tag, x=.5, y=.5, **k):
    return {'op': 'one', 'tag': tag, 'at': [x, y], **k}


C = {'op': 'counter'}


def R(*sets, focal=(), stations=(), **k):
    out = {'focal': list(focal), 'stations': list(stations), 'corners_vary': False, 'corners_on': 'N', 'front_tight': True, 'sets': list(sets), 'small': [], 'fill': 1.0, **k}
    return {a: b for a, b in out.items() if b != [] or a == 'small'}


bed = R(once('N', 'nightstand', 'bed', 'nightstand', 'wardrobe', 'washstand', 'sideboard', 'mirror'), once('W', 'chest', 'desk', 'wardrobe', 'chest', 'bookshelf', 'potted_tree'),
        O('reading_table', .6, .75, from_cells=30), E('potted_tree', 'chest_low', '', 'reading_chair', '', 'chest_low'))
store = R(L('N', 'cask_rack', 'shelf', 'shelf', 'grain_sacks', 'crate_stack'), L('W', 'crate_stack', 'grain_sacks', 'shelf', 'cask_rack'), G('isle_crates', from_cells=30, most=4),
          E('grain_barrel', 'grain_barrel', 'low_crates', '', '', again=True))
office = R(once('N', 'bookshelf', 'desk', 'bookshelf', 'strongbox', 'globe', 'bookshelf', 'bookshelf'), once('W', 'bookshelf', 'bookshelf', 'strongbox', 'couch', 'potted_tree'),
           O('study_table', .55, .65, from_cells=16, to_cells=45), G('study_table', chair='chair', gap=1, most=3, each=30, from_cells=46), G('book_row', gap=1, most=4, from_cells=70), E('potted_tree', 'reading_chair', 'floor_light', 'chest_low', '', 'low_crates', again=True))
kitchen = R(L('N', 'hutch', 'jar_shelf', 'cask_rack', 'hutch', 'grain_sacks'), L('W', 'grain_sacks', 'jar_shelf', 'hutch', 'cask_rack'), G('long_board', bench='dining_bench', gap=1, most=2, from_cells=60), G('kitchen_isle', most=3, each=22),
            E('grain_barrel', 'baskets', 'baskets', '', 'tub', 'baskets'), focal=['stove'])
guard = R(O('map_table', .5, .5, from_cells=14), L('N', 'weapon_rack', 'chest', 'weapon_rack', 'armour_figure', 'cask_rack'), L('W', 'armour_figure', 'weapon_rack', 'desk', 'chest'), G('study_table', bench='dining_bench', most=2),
          E('grain_barrel', 'low_crates', '', '', again=True))
library = R(G('book_row', gap=1, most=4, from_cells=90, way='x', **{'in': [.5, .0, 1.0, .5]}), L('N', 'bookshelf', 'bookshelf', 'bookshelf', 'bookshelf', 'globe'), L('W', 'bookshelf', 'bookshelf', 'bookshelf', 'lectern'), G('study_table', chair='chair', gap=1, most=4),
            E('reading_chair', 'floor_light', '', 'potted_tree', '', ''))
vault = R(L('N', 'strongbox', 'open_chest', 'strongbox', 'strongbox', 'open_chest'), L('W', 'strongbox', 'strongbox', 'open_chest'), G('chest_low', gap=2, from_cells=20, most=6), E('low_crates', '', 'chest_low', ''))
arms = R(L('N', 'weapon_wall', 'armour_figure', 'weapon_rack', 'armour_figure'), L('W', 'armour_figure', 'weapon_wall', 'weapon_rack'), G('display_swords', gap=2, most=4), E('low_crates', 'chest_low', '', '', again=True))
bunks = R(L('N', 'row_bunk', 'nightstand'), L('W', 'row_bunk', 'chest'), O('study_table', .6, .6, from_cells=30), E('chest_low', '', 'grain_barrel', '', again=True))

SETS = {
    'farmhouse': {  # a yeoman's hall: the fire and its chairs, the long board before it, the cook's corner, wool and seed along the walls
        'living_room': R(L('N', 'hutch', 'own_wheel', 'jar_shelf', 'sideboard', 'seed_drawers', 'grain_sacks'), L('W', 'log_pile', 'hutch', 'jar_shelf', 'chest', 'cask_rack', 'grain_sacks'), G('long_board', bench='dining_bench', most=2), G('kitchen_isle', most=2),
                         E('baskets', 'grain_barrel', 'grain_barrel', 'baskets', 'tub', '', 'low_crates', 'baskets', 'grain_barrel', '', again=True), focal=['hearth'], one_room=['bed'], by_fire=['reading_chair', 'reading_chair'], may_move=True),
        'kitchen': R(L('N', 'hutch', 'jar_shelf', 'grain_sacks'), L('W', 'jar_shelf', 'cask_rack', 'hutch'), G('kitchen_isle', most=2), E('grain_barrel', 'baskets', 'baskets', '', 'tub')), 'bedroom': bed},
    'barn': {  # stalls along the north wall, the hay mow and the harness along the west one, the threshing floor between with a rick, a workbench and the barrow
        'threshing_floor': R(L('N', 'horse_stall'), L('W', 'hay_bales', 'saddle_rack', 'hay_bales', 'tool_rack', 'grain_sacks', 'hay_bales'), G('hay_heap', gap=2, most=2), O('barrow', .5, .6), O('workbench', .3, .7), O('feed_trough', .7, .7),
                             E('hay_low', 'hay_low', 'grain_barrel', 'grain_barrel', '', 'hay_low', 'low_crates', 'tub', '', again=True))},
    'stables': {
        'stalls': R(L('N', 'horse_stall'), L('W', 'horse_stall'), G('feed_trough', gap=1, most=2), G('hay_heap', gap=2, most=1), E('hay_low', 'hay_low', '', 'tub', 'grain_barrel', '', again=True)),
        'tack_room': R(L('N', 'saddle_rack', 'saddle_rack', 'chest', 'shelf'), L('W', 'saddle_rack', 'grain_sacks', 'chest'), O('workbench', .55, .6, from_cells=12), E('grain_barrel', 'grain_barrel', 'low_crates', '')),
        'office': office, 'hayloft': R(L('N', 'hay_bales'), L('W', 'hay_bales'), G('hay_heap', gap=2, from_cells=24, most=4), E('hay_low', 'hay_low', '', again=True))},
    'alchemist': {  # one open shop: the brewing corner at the back, herbs to pick on tables before the counter
        'shop_floor': R(C, L('N', 'jar_shelf', 'jar_shelf', 'bookshelf'), L('W', 'jar_shelf', 'bookshelf', 'jar_shelf', 'seed_drawers'), G('herb_table', gap=1, most=4, each=16), E('potted_tree', 'baskets', 'tub', '', 'arena_bench', '', 'low_crates', 'potted_tree', ''),
                        focal=['counter'], stations=['alchemist_table', 'cauldron']), 'bedroom': bed},
    'tailor': {  # looms at the back wall, bolts of cloth on tables, the mirror behind its screen
        'shop_floor': R(C, once('N', 'cloth_shelf', 'mirror', 'folding_screen'), L('N', 'cloth_shelf', 'cloth_shelf', 'cloth_bolts'), L('W', 'cloth_shelf', 'cloth_bolts', 'wardrobe', 'cloth_shelf'), G('cloth_table', gap=1, most=4, each=16),
                        E('dress_form', 'dress_form', '', 'arena_bench', '', 'baskets', 'dress_form', ''), focal=['counter'], stations=['loom', 'spinning_wheel']), 'bedroom': bed},
    'bowyer': {
        'shop_floor': R(C, L('N', 'weapon_rack', 'weapon_wall', 'rope_shelf'), L('W', 'log_pile', 'rope_shelf', 'weapon_rack'), G('workbench', gap=1, most=4), E('low_crates', 'rope_coil', '', 'arena_bench', '', 'grain_barrel', 'baskets', ''),
                        focal=['counter'], stations=['fletching_bench', 'target']), 'bedroom': bed},
    'carpenter': {
        'shop_floor': R(C, L('N', 'timber_stack', 'tool_rack', 'shelf', 'log_pile'), L('W', 'timber_stack', 'log_pile', 'tool_rack', 'crate_stack'), G('workbench', gap=1, most=6), E('low_crates', 'rope_coil', '', 'grindstone', '', 'low_crates', 'grain_barrel', '', 'barrow'), focal=['counter']), 'bedroom': bed},
    'provisioner': {
        'shop_floor': R(C, L('N', 'jar_shelf', 'cask_rack', 'jar_shelf', 'hutch'), L('W', 'cask_rack', 'jar_shelf', 'grain_sacks'), G('goods_table', gap=1, most=4, each=16), E('baskets', 'baskets', 'grain_barrel', 'grain_barrel', '', 'baskets', 'baskets', ''), focal=['counter']),
        'storeroom': store, 'bedroom': bed},
    'fishmonger': {
        'fish_stall': R(C, L('N', 'rope_shelf', 'cask_rack', 'crate_stack'), L('W', 'cask_rack', 'grain_sacks', 'rope_shelf'), G('fish_table', gap=1, most=4, each=16), E('tub', 'tub', 'net_heap', '', 'grain_barrel', 'rope_coil', ''), focal=['counter']), 'storeroom': store},
    'shipwright': {
        'slipway': R(O('hull', .5, .42), L('N', 'timber_stack', 'tool_rack', 'timber_stack', 'log_pile'), L('W', 'timber_stack', 'rope_shelf', 'tool_rack'), G('timber_heap', gap=1, most=3, way='x', **{'in': [.0, .55, 1.0, .8]}), G('workbench', gap=1, most=3), E('rope_coil', 'tub', 'net_heap', '', 'low_crates', 'low_crates', '', 'grain_barrel', '', again=True)),
        'workshop': R(L('N', 'rope_shelf', 'tool_rack', 'log_pile'), L('W', 'rope_shelf', 'crate_stack'), G('workbench', gap=1, most=2), E('rope_coil', 'low_crates', ''), focal=['stove']), 'storeroom': store},
    'jeweler': {
        'jewel_bench': R(C, L('N', 'strongbox', 'bookshelf', 'mirror', 'sideboard'), L('W', 'bookshelf', 'strongbox', 'sideboard'), G('jewel_case', gap=1, most=4, each=16), E('potted_tree', '', 'reading_chair', 'floor_light', '', 'potted_tree'), focal=['counter']),
        'vault': vault, 'bedroom': bed},
    'scribe': {'scriptorium': R(L('N', 'bookshelf', 'bookshelf', 'lectern'), L('W', 'bookshelf', 'bookshelf', 'desk'), G('study_table', chair='chair', gap=1, most=4), E('reading_chair', 'floor_light', '', 'potted_tree', ''), stations=['scribe_table']), 'library': library, 'bedroom': bed},
    'bank': {
        'counting_room': R(C, L('N', 'strongbox', 'bookshelf', 'bookshelf', 'sideboard'), L('W', 'couch', 'bookshelf', 'potted_tree', 'couch', 'strongbox'), G('study_table', chair='chair', gap=2, most=6), E('potted_tree', 'arena_bench', 'floor_light', '', '', again=True), focal=['counter']),
        'vault': vault, 'office': office, 'guard_room': guard},
    'barracks': {
        'barracks_room': R(L('N', 'row_bunk', 'chest'), L('W', 'row_bunk', 'nightstand'), G('mid_bunk', gap=1, most=4), G('study_table', bench='dining_bench', gap=1, most=3), E('grain_barrel', 'chest_low', '', 'weapon_stand', '', again=True), focal=['hearth']), 'guard_room': guard, 'armoury_hall': arms},
    'jail': {
        'guard_room': guard, 'office': office,
        'dungeon_cells': R(L('N', 'straw_heap', '', 'straw_bed', ''), L('W', 'straw_bed', '', 'straw_heap', ''), E('tub', '', 'hay_low', '', ''))},
    'hospital': {
        'apothecary': R(L('N', 'jar_shelf'), L('W', 'jar_shelf', 'seed_drawers'), G('herb_table', most=2, from_cells=16), E('baskets', 'potted_tree', '', 'tub'), stations=['cauldron']), 'office': office, 'bedroom': bed,
        'sick_ward': R(L('N', 'ward_bed', 'nightstand', 'ward_bed', 'folding_screen'), L('W', 'ward_bed', 'washstand', 'ward_bed', 'folding_screen'), G('herb_table', gap=2, most=2), E('potted_tree', 'arena_bench', '', 'tub', 'baskets', ''), focal=['hearth'])},
    'brothel': {
        'parlour': R(L('N', 'couch', 'sideboard', 'couch', 'wine_rack', 'potted_tree'), L('W', 'wine_rack', 'couch', 'folding_screen', 'couch'), G('gaming_table', chair='chair', gap=1, most=3), E('potted_tree', 'reading_chair', 'floor_light', 'reading_chair', '', again=True), focal=['hearth']),
        'kitchen': kitchen, 'boudoir': bed},
    'warehouse': {
        'warehouse_floor': R(L('N', 'crate_stack', 'crate_stack', 'cask_rack', 'grain_sacks'), L('W', 'cask_rack', 'crate_stack', 'grain_sacks', 'crate_stack'), G('isle_crates', gap=1, most=8), E('grain_barrel', 'grain_barrel', 'low_crates', '', '', 'rope_coil', 'low_crates', '', again=True)), 'office': office},
    'shack': {'living_room': R(L('N', 'shelf', 'grain_sacks', 'chest'), L('W', 'log_pile', 'shelf'), O('table', .6, .6), E('baskets', 'grain_barrel', '', 'tub'), focal=['stove'], one_room=['straw_bed'])},
    'warriors_guild': {
        'training_hall': R(L('N', 'weapon_wall', 'armour_figure', 'weapon_rack', 'stand_flag'), L('W', 'armour_figure', 'weapon_rack', 'weapon_wall', 'stand_flag'), E('training_dummy', 'arena_bench', 'training_dummy', 'arena_bench', '', again=True, most=6), focal=['hearth'],
                          around={'of': 'ring', 'tag': 'arena_bench', 'gap': 1}),
        'armoury_hall': {**arms, 'sets': [O('map_table', .5, .5, from_cells=20)] + arms['sets']}, 'office': office, 'bunk_room': bunks},
    'mages_guild': {
        'library': library,
        'laboratory': R(L('N', 'jar_shelf', 'bookshelf', 'jar_shelf', 'globe'), L('W', 'bookshelf', 'jar_shelf', 'lectern'), G('herb_table', gap=1, most=2), E('potted_tree', 'low_crates', 'floor_light', ''), stations=['cauldron', 'enchanter_table', 'scribe_table'], may_move=True, needs=['enchanter_table']),
        'scriptorium': library, 'office': office},
    'rangers_guild': {
        'archery_range': R(once('N', 'target', '', 'target', '', 'target'), L('N', 'weapon_rack', 'weapon_wall', 'log_pile'), L('W', 'weapon_rack', 'log_pile', 'weapon_wall', 'stand_flag'), G('long_board', bench='dining_bench', gap=1, most=2), E('grain_barrel', 'baskets', '', 'arena_bench', '', 'low_crates', '', again=True), focal=['hearth']),
        'workshop': R(L('N', 'log_pile', 'rope_shelf', 'weapon_rack'), L('W', 'rope_shelf', 'tool_rack'), G('workbench', gap=1, most=4), E('rope_coil', 'low_crates', '', 'grain_barrel')), 'office': office, 'bunk_room': bunks},
    'manor': {
        'living_room': R(L('N', 'sideboard', 'bookshelf', 'couch', 'bookshelf', 'armour_figure', 'potted_tree'), L('W', 'armour_figure', 'sideboard', 'couch', 'bookshelf', 'wine_rack'), G('long_board', bench='dining_bench', gap=1, most=2), E('potted_tree', 'reading_chair', 'floor_light', 'reading_chair', '', '', again=True), focal=['hearth']),
        'kitchen': kitchen, 'storeroom': store, 'bedroom': bed, 'library': library},
    'temple': {
        'sacristy': R(L('N', 'wardrobe', 'bookshelf', 'chest', 'sideboard'), L('W', 'bookshelf', 'desk', 'wardrobe', 'chest'), G('study_table', chair='chair', most=2), E('chest_low', 'potted_tree', '', 'floor_light')), 'bedroom': bed},
    'fighting_pit': {
        'arena': R(L('N', 'arena_bench', 'arena_bench', 'weapon_wall', 'armour_figure'), L('W', 'arena_bench', 'arena_bench', 'cask_rack', 'weapon_rack'), E('arena_bench', 'grain_barrel', 'arena_bench', 'floor_light', '', again=True), around={'of': 'ring', 'tag': 'arena_bench', 'gap': 1, 'corner': 'floor_light'}),
        'taproom': R(L('N', 'cask_rack', 'wine_rack', 'hutch'), L('W', 'cask_rack', 'hutch'), G('gaming_table', chair='chair', gap=1, most=3), E('grain_barrel', 'grain_barrel', '', 'low_crates', ''), focal=['bar_counter']), 'guard_room': guard, 'storeroom': store},
    'inn': {
        'dining_room': R(L('N', 'hutch', 'sideboard', 'couch', 'wine_rack'), L('W', 'couch', 'hutch', 'potted_tree'), G('study_table', bench='dining_bench', gap=1, most=4), E('potted_tree', 'grain_barrel', '', 'floor_light', '', again=True)),
        'kitchen': kitchen, 'cellar_store': store, 'guest_room': bed},
    'castle': {
        'great_hall': R(L('N', 'sideboard', 'armour_figure', 'weapon_wall', 'stand_flag', 'chest', 'bookshelf'), L('W', 'stand_flag', 'armour_figure', 'chest', 'weapon_wall'), G('long_board', bench='dining_bench', gap=1, most=6, each=999),
                        E('floor_light', 'grain_barrel', '', 'arena_bench', '', again=True), focal=['hearth']),
        'gatehouse': guard, 'armoury_hall': arms, 'kitchen': kitchen, 'treasury': vault, 'storeroom': store, 'royal_chambers': bed},
}


# whole upper floors (one room, "loft"): where those of the house sleep and what they keep
quarters = R(O('map_table', .85, .15, from_cells=50), L('N', 'row_bunk', 'chest'), L('W', 'row_bunk', 'nightstand'), G('mid_bunk', gap=1, most=4, each=30), G('study_table', bench='dining_bench', gap=1, most=3, each=60), E('chest_low', 'grain_barrel', '', 'weapon_stand', '', 'low_crates', '', again=True))
SETS['temple']['loft'] = R(L('N', 'row_bunk', 'nightstand', 'row_bunk', 'bookshelf'), L('W', 'bookshelf', 'bookshelf', 'lectern', 'wardrobe', 'bookshelf', 'sideboard'), G('study_table', chair='chair', gap=2, most=6, each=40), E('potted_tree', 'chest_low', '', 'reading_chair', 'floor_light', '', again=True))
SETS['hospital']['loft'] = R(L('N', 'ward_bed', 'nightstand', 'ward_bed', 'folding_screen'), L('W', 'ward_bed', 'washstand', 'ward_bed', 'jar_shelf'), G('mid_bunk', gap=1, most=3), G('herb_table', gap=1, most=3), E('potted_tree', 'arena_bench', '', 'tub', 'baskets', '', again=True))
SETS['jail']['loft'] = quarters
for _t in ('temple', 'hospital'):  # (a whole upper floor that is one bedroom: more than one sleeps there)
    SETS[_t]['bedroom'] = {**bed, 'sets': [{**x, 'to_cells': 60} for x in bed['sets'][:2]] + [{**x, 'from_cells': 61} for x in SETS[_t]['loft']['sets']] + [{**x, 'to_cells': 60} for x in bed['sets'][2:]]}
SETS['fighting_pit']['loft'] = {**quarters, 'sets': [G('display_swords', gap=2, most=2)] + quarters['sets']}
SETS['castle']['bedroom'] = R(L('N', 'row_bunk', 'chest', 'wardrobe', most=5), L('W', 'row_bunk', 'nightstand', 'chest', 'shelf', most=9), G('study_table', bench='dining_bench', gap=2, most=4, each=999), E('chest_low', 'grain_barrel', '', 'weapon_stand', '', 'low_crates', '', '', again=True))
SETS['castle']['royal_chambers'] = R(once('N', 'nightstand', 'bed', 'nightstand', 'wardrobe', 'washstand', 'mirror'), L('N', 'bookshelf', 'couch', 'stand_flag', 'armour_figure', 'chest'), once('W', 'folding_screen', 'desk', 'wardrobe', 'wardrobe', 'chest'),
                                        L('W', 'bookshelf', 'bookshelf', 'chest', 'couch', 'stand_flag'),
                                        G('book_row', gap=1, most=6, way='x', **{'in': [.0, .56, .52, 1.0]}), G('reading_table', chair='couch', gap=2, most=2, **{'in': [.0, .22, .42, .56]}),  # his library
                                        O('altar', .78, .56), G('pew_free', gap=1, most=4, way='x', **{'in': [.56, .62, 1.0, 1.0]}),  # her chapel
                                        G('long_board', chair='chair', gap=1, most=2, **{'in': [.42, .16, 1.0, .54]}), G('map_table', gap=1, most=1),
                                        E('potted_tree', 'chest_low', '', 'reading_chair', 'floor_light', 'reading_chair', '', again=True))


def lodging(shop):
    """A shopkeeper's bed in the back corner; where that part of the house is large, his trade goes on in the rest of it."""
    lines = [x for x in shop['sets'] if x['op'] == 'line' and x.get('again')]
    tables = [{**x, 'from_cells': 34, 'each': 18} for x in shop['sets'] if x['op'] == 'grid']
    return R(once('N', 'nightstand', 'bed', 'nightstand', 'wardrobe', 'washstand', 'sideboard'), *lines[:1], once('W', 'chest', 'desk', 'wardrobe', 'chest'), *lines[1:], *tables, E('potted_tree', 'chest_low', '', 'reading_chair', '', again=True))


for _t, _rooms in SETS.items():
    _main = _rooms.get('shop_floor', _rooms.get('scriptorium', _rooms.get('jewel_bench')))
    if _main and 'bedroom' in _rooms:
        _rooms['bedroom'] = lodging(_main)
for _t in SETS:  # any other upper floor of one room
    SETS[_t].setdefault('loft', store if _t in ('warehouse', 'storehouse', 'barn') else quarters if 'guard_room' in SETS[_t] else {**bed, 'sets': bed['sets'][:2] + [L('N', 'chest', 'wardrobe', 'bookshelf'), L('W', 'grain_sacks', 'shelf', 'crate_stack'), G('study_table', chair='chair', gap=1, most=2)] + bed['sets'][2:]})
SETS['trader_yard'] = SETS['warehouse']
SETS['storehouse'] = {'storeroom': store}
SETS['villa'] = {k: v for k, v in SETS['manor'].items() if k != 'storeroom'}

# rooms of the open floor that would be a few cells of something else: they belong to the main room
INSTEAD = {'tailor': {'loom_room': 'shop_floor', 'fitting_room': 'shop_floor', 'storeroom': 'shop_floor'}, 'bowyer': {'workshop': 'shop_floor', 'storeroom': 'shop_floor'}, 'bank': {'guard_room': 'counting_room', 'storeroom': 'counting_room'}, 'barracks': {'guard_room': 'barracks_room', 'storeroom': 'armoury_hall'}, 'alchemist': {'storeroom': 'shop_floor', 'laboratory': 'shop_floor'}, 'carpenter': {'storeroom': 'shop_floor', 'workshop': 'shop_floor'},
           'fishmonger': {'storeroom': 'fish_stall'}, 'shipwright': {'storeroom': 'slipway', 'workshop': 'slipway'}, 'provisioner': {'storeroom': 'shop_floor'}, 'mages_guild': {'scriptorium': 'library'}, 'manor': {'storeroom': 'kitchen'},
           'castle': {'gatehouse': 'great_hall', 'armoury_hall': 'great_hall', 'storeroom': 'kitchen'}, 'barn': {'animal_pens': 'threshing_floor', 'storeroom': 'threshing_floor'}, 'inn': {'cellar_store': 'kitchen'}, 'farmhouse': {'storeroom': 'kitchen'}, 'fighting_pit': {'storeroom': 'taproom', 'guard_room': 'taproom'}, 'scribe': {'storeroom': 'scriptorium', 'library': 'scriptorium'}, 'hospital': {'storeroom': 'apothecary'},
           'warriors_guild': {'storeroom': 'armoury_hall'}, 'rangers_guild': {'storeroom': 'workshop'}, 'jail': {'storeroom': 'guard_room'}, 'jeweler': {'storeroom': 'jewel_bench', 'vault': 'jewel_bench'}, 'brothel': {'storeroom': 'parlour'}}

wall = lambda *s, **k: {'sizes': [list(x) for x in s] or [[1, 1]], 'place': 'wall', **k}
free = lambda *s, **k: {'sizes': [list(x) for x in s] or [[1, 1]], 'place': 'centre', **k}
PIECES = {'bed': {**wall((2, 2), (1, 2), role='bed'), 'required': True}, 'row_bunk': wall((1, 2), role='bed'), 'ward_bed': wall((1, 2), role='bed'), 'book_row': free((2, 1)), 'pew_free': free((2, 1), role='seat'), 'mid_bunk': free((2, 1), role='bed', lengthwise=True), 'straw_bed': wall((1, 2), role='bed'), 'straw_heap': wall((1, 2)),
          'sideboard': wall((2, 1)), 'wine_rack': wall(), 'potted_tree': free(), 'folding_screen': wall(), 'globe': wall(), 'lectern': wall(), 'weapon_wall': wall((2, 1), (1, 1)), 'weapon_stand': free(),
          'horse_stall': wall((2, 3)), 'hay_heap': free((2, 2)), 'timber_heap': free((2, 1)), 'hull': free((5, 3), (3, 5), (3, 1)), 'feed_trough': free((2, 1)), 'cask_rack': wall(), 'kitchen_isle': free((2, 1)), 'herb_table': free((2, 1)), 'jewel_case': free((2, 1)), 'map_table': free((2, 1)), 'goods_chairs': free(), 'counter_gate': free(blocks=False), 'timber_stack': wall((2, 1)), 'log_pile': wall((2, 1)), 'couch': wall(role='seat')}
# type -> its floor and the finish of its walls
MORE = {'barn': {'floor': 'earth', 'finish': 'log'}, 'stables': {'floor': 'earth', 'finish': 'log'}, 'shack': {'finish': 'log'}}
MODELS = {**{t: {'mesh': 'home_' + m, 'top': 0} for t, m in {'display_bows': 'bow_table', 'display_wood': 'wood_table', 'display_clothes': 'clothes_table', 'chains': 'chains', 'stocks': 'stocks'}.items()},  # (fine/trades.py)
          **{t: {'mesh': 'home_' + t, 'top': 0} for t in ('bow_wall', 'axe_wall', 'shield_wall')}, 'brazier': {'mesh': 'fine_brazier', 'top': 0},
          'stage': {'mesh': 'home_stage', 'scale': 1.4286, 'top': 0}, 'hanging_cage': {'mesh': 'home_gibbet', 'scale': .72, 'top': 0},
          'suit_plate': {'mesh': 'home_suit_plate', 'scale': .9, 'top': 0}, 'suit_steel': {'mesh': 'home_suit_steel', 'scale': .9, 'top': 0}, 'suit_leather': {'mesh': 'home_suit_leather', 'scale': .9, 'top': 0},  # (fine/arms.py: in the hero's own home)
          'hay_heap': {'mesh': 'out_hay_stack', 'top': 0}, 'timber_heap': {'mesh': 'home_plank_stack', 'top': 0}, 'hull': {'mesh': 'fine_boat', 'scale': {'5': 1.62, '3': 1.0}, 'top': 0}, 'feed_trough': {'mesh': 'out_trough_feed', 'top': 0}, 'book_row': {'mesh': 'bookshelf_m', 'top': 0}, 'pew_free': {'mesh': 'fine_bench_min', 'top': 0}, 'mid_bunk': {'mesh': 'bunk_m'}, 'row_bunk': {'mesh': 'bunk_m'}, 'ward_bed': {'mesh': 'sick_bed_m'}, 'straw_heap': {'mesh': 'out_hay_stack', 'scale': .55, 'top': 0}, 'kitchen_isle': {'mesh': 'home_kitchen_table', 'bare': True, 'top': .84}, 'jewel_case': {'mesh': 'home_jewel_case', 'bare': True, 'top': .86}, 'map_table': {'mesh': 'home_map_table', 'bare': True, 'top': .8},
          'four_poster': {'mesh': 'home_four_poster', 'top': 0}, 'key_board': {'mesh': 'home_key_board', 'top': 0}, 'hide_rug': {'mesh': 'home_hide_rug', 'top': 0},  # (fine/lodging.py)
          'herb_table': {'mesh': 'home_brew_table', 'bare': True, 'top': .84}, 'goods_chairs': {'mesh': 'chair_m'},
          'sideboard': {'mesh': 'home_sideboard', 'top': 0}, 'wine_rack': {'mesh': 'home_wine_rack', 'top': 0}, 'potted_tree': {'mesh': 'home_potted_tree', 'top': 0}, 'folding_screen': {'mesh': 'home_folding_screen', 'top': 0}, 'globe': {'mesh': 'home_globe', 'top': 0}, 'lectern': {'mesh': 'home_lectern', 'top': 0},
          'weapon_wall': {'mesh': 'sn_blades', 'top': 0}, 'weapon_stand': {'mesh': 'sn_blades', 'top': 0}, 'horse_stall': {'mesh': 'out_stall', 'top': 0}, 'counter_gate': {'mesh': 'home_gate', 'turn_add': 90, 'top': 0}}

# rooms that keep their own middle (an aisle, a dais, the bar) and get their walls lined
WALLS = {('temple', 'nave'): [L('N', 'floor_light', 'arena_bench', 'potted_tree', 'bookshelf'), L('W', 'bookshelf', 'lectern', 'floor_light', 'chest', 'potted_tree'), E('floor_light', '', 'arena_bench', '', '', again=True)],
         ('castle', 'throne_room'): [L('N', 'armour_figure', 'stand_flag', 'couch', 'stand_flag'), L('W', 'stand_flag', 'armour_figure', 'bookshelf', 'armour_figure', 'stand_flag'), E('floor_light', '', '', 'potted_tree', '', '', '', again=True)],
         ('inn', 'taproom'): [L('N', 'hutch', 'cask_rack', 'wine_rack'), L('W', 'cask_rack', 'hutch'), G('gaming_table', chair='chair', gap=1, most=4), E('grain_barrel', 'grain_barrel', '', 'low_crates', '', again=True)]}

# houses that keep the layout they were approved with (the big taverns with their booths): what is added afterwards along the walls and the front
NIGHT = {'taproom': {'N': ['portrait_man_m@1.1', 'skull_mounted_m@1.2', 'clock_m@1.1'], 'W': ['tapestry_m@0.6', 'skull_mounted_m@1.2']}, 'kitchen': {'N': ['home_herb_rail'], 'W': ['shelf_herbs_m@1.15']}, 'guest_room': {'W': ['', 'portrait_man_m@1.1'], 'N': ['tapestry_m@0.6']},
         'corridor': {'N': ['portrait_man_m@1.1'], 'W': ['tapestry_m@0.6']}}  # what hangs in the drawn taverns with beds
AFTER = {'tavern': {'taproom': [C, L('N', 'cask_rack', 'hutch', 'wine_rack', 'keg_stack'), L('W', 'wine_rack', 'cask_rack', 'hutch', 'sideboard'), G('gaming_table', chair='chair', gap=1, most=6, each=26),
                                E('grain_barrel', 'grain_barrel', '', 'arena_bench', 'floor_light', '', again=True)],
                    'kitchen': [L('N', 'hutch', 'jar_shelf', 'cask_rack'), L('W', 'jar_shelf', 'grain_sacks', 'hutch'), G('kitchen_isle', most=1), E('baskets', 'grain_barrel', '', again=True)],
                    'guest_room': [once('N', 'nightstand', 'wardrobe'), once('W', 'chest', 'washstand', 'wardrobe'), E('potted_tree', 'chest_low', '')]}}

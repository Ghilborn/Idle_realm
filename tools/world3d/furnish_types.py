"""Writes the room plans of the trades, farms and halls (data/world3d/furnish/<type>.json; S3-19 to S3-30, S3-36) and the shared row "_all" of
data/world3d/kit.json, "new": which finely made model stands for which piece. What the three approved plans (house, blacksmith, general_store) say stays theirs.

  python tools/world3d/furnish_types.py [type ...]

A plan: rooms (what holds the light, the rows, the walls from the back corner outward, what stands low along the front), what hangs on which wall.
The words are those of InteriorLayout._compose_room and Furnish.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
wall = lambda *s, **k: {'sizes': [list(x) for x in s] or [[1, 1]], 'place': 'wall', **k}  # (InteriorLayout keeps it to walls that are there)
free = lambda *s, **k: {'sizes': [list(x) for x in s] or [[1, 1]], 'place': 'centre', **k}
ONE = {'unique': True}
# type: (what a wing is, the rooms with walls of their own when they stand before the others, one more layout)
OPEN = {'barn': ('threshing_floor', []), 'alchemist': ('shop_floor', []), 'tailor': ('fitting_room', []), 'bowyer': ('shop_floor', []), 'carpenter': ('storeroom', []),
        'fishmonger': ('storeroom', []), 'shipwright': ('storeroom', []), 'jeweler': ('jewel_bench', ['vault']), 'scribe': ('library', []), 'bank': ('counting_room', ['vault', 'office', 'guard_room']),
        'barracks': ('barracks_room', []), 'jail': ('guard_room', ['dungeon_cells']), 'hospital': ('sick_ward', ['office']), 'brothel': ('parlour', ['boudoir']), 'stables': ('tack_room', ['office', 'tack_room']),
        'warehouse': ('warehouse_floor', ['office']), 'trader_yard': ('warehouse_floor', ['office']), 'storehouse': ('storeroom', []), 'shack': ('living_room', []), 'warriors_guild': ('armoury_hall', ['office', 'bunk_room']),
        'mages_guild': ('library', ['office']), 'rangers_guild': ('workshop', ['office', 'bunk_room']), 'manor': ('storeroom', []), 'villa': ('library', []), 'temple': ('sacristy', ['sacristy']),
        'fighting_pit': ('taproom', []), 'inn': ('taproom', ['guest_room', 'kitchen']), 'castle': ('storeroom', ['treasury'])}
# islands for the middle of a big open room, one for every so many cells
MIDDLE = {('alchemist', 'shop_floor'): ('goods_table', 16), ('alchemist', 'laboratory'): ('work_table', 16), ('tailor', 'shop_floor'): ('cloth_table', 14), ('tailor', 'fitting_room'): ('dress_form', 7), ('tailor', 'loom_room'): ('cloth_table', 16),
          ('bowyer', 'shop_floor'): ('display_swords', 16), ('bowyer', 'workshop'): ('workbench', 18), ('carpenter', 'workshop'): ('workbench', 20), ('carpenter', 'shop_floor'): ('work_table', 16), ('fishmonger', 'fish_stall'): ('fish_table', 8),
          ('shipwright', 'slipway'): ('workbench', 44), ('scribe', 'scriptorium'): ('work_table', 16), ('scribe', 'library'): ('table', 14), ('provisioner', 'shop_floor'): ('goods_table', 14), ('barn', 'threshing_floor'): ('hay_heap', 14),
          ('mages_guild', 'laboratory'): ('work_table', 24), ('castle', 'treasury'): ('chest_low', 6), ('jeweler', 'vault'): ('chest_low', 12), ('bank', 'counting_room'): ('table', 34), ('brothel', 'parlour'): ('table', 26), ('shipwright', 'workshop'): ('rope_coil', 7), ('rangers_guild', 'workshop'): ('workbench', 12), ('hospital', 'apothecary'): ('work_table', 12),
          ('warriors_guild', 'armoury_hall'): ('display_swords', 12), ('manor', 'storeroom'): ('low_crates', 8), ('farmhouse', 'living_room'): ('kitchen_table', 26)}
PIECES = {
    'study_table': free((2, 1)), 'row_bunk': free((2, 1), role='bed', lengthwise=True), 'long_board': free((3, 1)), 'column': free(), 
    'wardrobe': {'sizes': [[1, 1]], 'place': 'wall', 'unique': True}, 'washstand': {'sizes': [[1, 1]], 'place': 'wall'}, 'nightstand': {'sizes': [[1, 1]], 'place': 'wall'},
    'desk': wall(**ONE), 'shelf': wall((2, 1), (1, 1)), 'bookshelf': wall(), 'hutch': wall(), 'dining_bench': free((2, 1), role='seat'), 'kitchen_table': free((2, 1), **ONE),
    'grain_barrel': free(), 'grain_sacks': wall(), 'crate_stack': wall(), 'keg_stack': wall(), 'low_crates': free(), 'baskets': free(), 'stove': wall(**ONE),
    'cask_rack': wall((2, 1), **ONE), 'goods_table': free((3, 1), (2, 1)), 'cloth_table': free((2, 1)), 'chest_low': free(), 'dress_form': free(), 'ring': free((5, 5), (4, 4), (3, 3), blocks=False, **ONE), 'ward_bed': free((2, 1), role='bed', lengthwise=True), 'arena_bench': free((2, 1), role='seat'), 'fish_table': free((2, 1)), 'hay_heap': free(), 'altar': {**wall((2, 1), **ONE), 'gap_behind': True, 'back_wall_only': True}, 'throne': wall((1, 1), back_wall_only=True, **ONE), 'stand_flag': free(), 'hull': free((3, 1), **ONE), 'pew_row': free((2, 1), role='seat'), 'workbench': free((2, 1)), 'hay_bales': wall(), 'hay_low': free(), 'feed_trough': wall((2, 1)),
    'barrow': free((2, 1), **ONE), 'log_pile': wall(), 'steel_bars': wall(), 'grindstone': free(**ONE), 'armour_figure': wall(), 'display_swords': free((2, 1)),
    'net_heap': free(), 'rope_coil': free(), 'tub': free(), 'floor_light': free(), 'gaming_table': free(**ONE), 'cloth_shelf': wall((2, 1), (1, 1)), 'jar_shelf': wall((2, 1), (1, 1)),
    'rope_shelf': wall((2, 1), (1, 1)), 'cloth_bolts': wall(), 'seed_drawers': wall(**ONE), 'open_chest': wall(), 'work_table': free((2, 1)), 'reading_chair': free(role='seat'), 'reading_table': free((2, 1))}
BASE = ('hearth', 'crate_stack')  # (in _common.json too)

# --- which model stands for it -----------------------------------------------------------------------------------------------------
MODELS = {
    'stall': {'mesh': 'out_stall', 'top': 0}, 'ring': {'mesh': 'out_ring', 'scale': {'5': 1.66, '4': 1.3, '3': 1.0, '2': .66}, 'top': 0}, 'cell_bars': {'mesh': 'out_cell_bars', 'top': 0}, 'hay_heap': {'mesh': 'out_hay_stack', 'top': 0},
    'sickbed': {'mesh': 'sick_bed_m'}, 'ward_bed': {'mesh': 'sick_bed_m'}, 'arena_bench': {'mesh': 'fine_bench', 'top': 0}, 'straw_bed': {'mesh': 'straw_bed_m'}, 'bunk': {'mesh': 'bunk_m'}, 'stand_flag': {'mesh': 'out_flag', 'top': 0}, 'hull': {'mesh': 'fine_boat', 'top': 0},
    'pew_row': {'mesh': 'fine_bench', 'top': 0},
    'study_table': {'mesh': 'home_dining_table', 'top': .74}, 'row_bunk': {'mesh': 'bunk_m'}, 'column': {'mesh': 'home_column_banner', 'top': 0}, 'long_board': {'mesh': 'home_dining_table', 'scale': {'3': 1.35, '2': 1.0}, 'top': .74}, 
    'alchemist_table': {'mesh': 'st_alchemist_m'}, 'scribe_table': {'mesh': 'st_scribe_m'}, 'enchanter_table': {'mesh': 'st_enchanter_m'}, 'fletching_bench': {'mesh': 'st_fletcher_m'},
    'own_wheel': {'mesh': 'st_spinning_m'}, 'own_tools': {'mesh': 'home_tool_wall', 'top': 0}, 'own_mirror': {'mesh': 'home_mirror', 'top': 0},  # (of homes: no workplaces)
    'loom': {'mesh': 'st_loom_m'}, 'spinning_wheel': {'mesh': 'st_spinning_m'}, 'cauldron': {'mesh': 'st_cauldron_m'}, 'cooking_pot': {'mesh': 'st_cooking_pot_m'},
    'oven': {'mesh': 'fireplace_m', 'fire': [.22, .2, .42], 'top': 0}, 'training_dummy': {'mesh': 'training_dummy_m'}, 'target': {'mesh': 'archery_target_m', 'scale': .85},
    'strongbox': {'mesh': 'fine_chest_shut'}, 'open_chest': {'mesh': 'fine_chest_open'}, 'barrel': {'mesh': ['home_barrel_grain', 'st_barrel_k', 'home_barrel_flour']}, 'crate': {'mesh': 'fine_crates_lt', 'scale': .62},
    'sack': {'mesh': 'fine_one_sack'}, 'bench': {'mesh': 'fine_bench'}, 'pew': {'mesh': 'fine_bench'}, 'weapon_rack': {'mesh': 'home_spear_wall', 'top': 0}, 'armour_stand': {'mesh': 'arms_figure', 'top': 0},
    'armour_figure': {'mesh': 'arms_figure', 'top': 0}, 'display_swords': {'mesh': 'arms_swords', 'bare': True, 'top': .8}, 'tool_rack': {'mesh': 'home_tool_wall', 'top': 0}, 'saddle_rack': {'mesh': 'home_saddle', 'top': 0},
    'timber_stack': {'mesh': 'home_plank_stack', 'scale': {'3': 1.3, '2': 1.0}, 'top': 0}, 'candle_stand': {'mesh': 'floor_light_m'}, 'floor_light': {'mesh': 'floor_light_m'}, 'fish_tub': {'mesh': 'fine_tub'}, 'tub': {'mesh': 'fine_tub'},
    'couch': {'mesh': 'home_armchair'}, 'hay': {'mesh': 'out_hay_bale'}, 'hay_bales': {'mesh': 'out_hay_bale'}, 'hay_low': {'mesh': 'out_hay_bale'}, 'trough': {'mesh': 'out_trough_water'},
    'feed_trough': {'mesh': 'out_trough_feed'}, 'barrow': {'mesh': 'fine_barrow', 'scale': .9}, 'cart': {'mesh': 'fine_barrow'}, 'net_heap': {'mesh': 'out_net_pile'}, 'rope_coil': {'mesh': 'out_rope_bundle'}, 'net_rack': {'mesh': 'out_net_pile'},
    'stone_pile': {'mesh': 'fine_ore_heap'}, 'gaming_table': {'mesh': 'table_gambling_m'}, 'cloth_shelf': {'mesh': 'sn_shelf_cloth'}, 'jar_shelf': {'mesh': 'sn_shelf_jars'}, 'rope_shelf': {'mesh': 'sn_shelf_ropes'},
    'reading_chair': {'mesh': 'home_armchair'}, 'reading_table': {'mesh': 'home_dining_table', 'scale': .82}, 'workbench': {'mesh': 'st_workbench_m', 'bare': True, 'top': .84}, 'work_table': {'mesh': 'st_workbench_m', 'scale': .9, 'bare': True, 'top': .76},
    'cloth_table': {'mesh': 'yard_cloth_bolts', 'scale': 1.25, 'top': 0}, 'chest_low': {'mesh': ['fine_chest_open', 'fine_chest_shut']}, 'throne': {'mesh': 'home_throne', 'scale': .92, 'top': 0}, 'altar': {'mesh': 'home_altar', 'top': 0}, 'mirror': {'mesh': 'home_mirror', 'top': 0}, 'dress_form': {'mesh': 'home_dress_form', 'top': 0}, 'fish_table': {'mesh': 'home_fish_table', 'top': 0}, 'keg': {'mesh': 'home_cask_rack', 'scale': .62, 'top': 0}, 'steel_bars': {'mesh': 'home_steel_bars'}, 'grindstone': {'mesh': 'home_grindstone', 'scale': 1.05}, 'stove': {'mesh': 'home_stove', 'top': 0}, 'cask_rack': {'mesh': 'home_cask_rack', 'top': 0},
    'keg_stack': {'mesh': 'home_cask_rack', 'scale': .62, 'top': 0}, 'goods_table': {'mesh': 'home_produce_table', 'scale': {'3': 1.36, '2': 1.1}, 'bare': True, 'top': .72}, 'cloth_bolts': {'mesh': 'yard_cloth_bolts'}}

seat = {'tag': 'chair', 'at': 'front', 'of': 'desk'}
side = lambda **k: k


def room(focal=(), walls=(), front=(), rows=(), corners=('shelf',), group=(), then=(), beside=(), stations=(), with_=(), fill=.62, small=(), **k):
    out = {'focal': list(focal), 'beside': list(beside), 'stations': list(stations), 'with': list(with_), 'group': list(group), 'rows': list(rows), 'corners': list(corners),
           'corners_vary': False, 'corners_on': 'N', 'front_tight': True, 'walls': list(walls), 'then': list(then), 'front': list(front), 'small': list(small), 'fill': fill}
    return {a: b for a, b in {**out, **k}.items() if b != []or a == 'small'}


table = lambda seats=3, bench=True, tag='table', **k: {'tag': tag, 'seat': 'chair', 'seats': seats, **({'bench': 'dining_bench'} if bench else {}), **k}
BED = room(stations=['bed'], with_=[{'tag': 'nightstand', 'at': 'head', 'of': 'bed'}, {'tag': 'chest', 'at': 'foot', 'of': 'bed'}], corners=['wardrobe'], walls=['washstand@W', 'desk@N'], then=[seat], fill=.6)
STORE = room(corners=['cask_rack', 'shelf'], walls=['shelf@N', 'crate_stack@W', 'grain_sacks@W', 'shelf@W', 'grain_sacks@N'], front=['grain_barrel', 'low_crates', 'grain_barrel'], fill=.66)
OFFICE = room(focal=['desk'], corners=['bookshelf'], walls=['bookshelf@N', 'strongbox@W', 'bookshelf@W'], then=[seat], front=['low_crates'], fill=.6)
UP = {'type': 'bedroom', 'min_cells': 6, 'count': 1, 'floor': 'upper', 'stories': 2}
only = lambda t, n=9: [{'type': t, 'min_cells': n, 'count': 1}, UP]
BEDWALL = {'W': ['', 'portrait_man_m@1.1'], 'N': ['tapestry_m@0.6']}
STOREWALL = {'N': ['home_herb_rail', 'shelf_plain_m@1.2'], 'W': ['shelf_bottles_m@1.15']}

T = {
    'farmhouse': ("A farmer's house: one great kitchen under one roof with the bedrooms, the fire on the back wall, a long table with bread, the farm at the door: seed drawers, tools, sacks and baskets.",
        dict(layout=[{'type': 'living_room', 'min_cells': 14, 'count': 1}, {'type': 'bedroom', 'min_cells': 6, 'count': 2, 'floor': 'upper', 'stories': 2},
                     {'type': 'bedroom', 'min_cells': 8, 'count': 1, 'floor': 'ground', 'stories': 1, 'shaped': False, 'from_cells': 34, 'corner': [[4, 4], [4, 3], [3, 4], [3, 3]]},
                     {'type': 'bedroom', 'min_cells': 6, 'count': 1, 'floor': 'ground', 'stories': 1, 'shaped': True}], wing_room='kitchen', shut=['bedroom']),
        {'living_room': room(['hearth'], beside=['log_pile'], group=[table(4)], one_room=['bed'], corners=['hutch', 'grain_sacks', 'jar_shelf'], walls=['seed_drawers@W@far', 'hutch@N', 'grain_sacks@W@far', 'jar_shelf@N', 'grain_sacks@W', 'crate_stack@N@far', 'jar_shelf@W'],
                             then=[{'tag': 'kitchen_table', 'at': 'before', 'of': 'hutch', 'from_cells': 26}], front=['baskets', 'grain_barrel', 'baskets', 'low_crates', 'grain_barrel', 'baskets'], fill=.8, may_move=True),
         'kitchen': room(group=[{'tag': 'kitchen_table', 'from_cells': 6}], corners=['hutch', 'jar_shelf'], walls=['jar_shelf@W', 'hutch@N', 'grain_sacks@N'], front=['grain_barrel', 'baskets', 'baskets'], fill=.95), 'bedroom': BED},
        dict(dressing={'poor': 3, 'common': 5}, rug={'bedroom': 1.0, 'living_room': .3}, floor={'living_room': .8},
             sides={'living_room': {'W': ['home_herb_rail', 'home_tool_wall@0', 'home_herb_rail'], 'W_end': ['home_coat_hooks'], 'N': ['home_herb_rail', 'shelf_plain_m@1.25'], 'N_end': ['home_tool_wall@0']},
                    'kitchen': {'W': ['home_herb_rail'], 'N': ['shelf_bottles_m@1.15', 'home_herb_rail']}, 'bedroom': BEDWALL})),
    'barn': ('A barn: the threshing floor with hay to the eaves along the back walls, tools and sacks, the barrow in the middle; the pens with their troughs behind a low wall.', {},
        {'threshing_floor': room(corners=['hay_bales'], walls=['hay_bales@N', 'hay_bales@W', 'hay_bales@N', 'grain_sacks@W@far', 'hay_bales@N', 'grain_sacks@W@far', 'hay_bales@W'], group=[{'tag': 'barrow'}], front=['hay_low', 'low_crates', 'grain_barrel', 'hay_low'], fill=.55, focal=[]),
         'animal_pens': room(corners=['hay_bales'], walls=['trough@W', 'feed_trough@N', 'hay_bales@W', 'hay_bales@N'], front=['hay_low', 'hay_low', 'tub'], fill=.55)},
        dict(floor={'threshing_floor': 0}, sides={'threshing_floor': {'N_end': ['home_tool_wall@0', 'lantern_wall_m@1.3'], 'W_end': ['home_tool_wall@0'], 'W': ['', 'lantern_wall_m@1.3']}, 'animal_pens': {'N_end': ['lantern_wall_m@1.3'], 'W_end': ['home_coat_hooks']}})),
    'alchemist': ('The alchemist: cauldron and still at the back, shelves of bottles, dried herbs over all; the shop in front.', {},
        {'laboratory': room(stations=['alchemist_table', 'cauldron'], corners=['jar_shelf'], walls=['jar_shelf@N', 'bookshelf@W', 'jar_shelf@W', 'jar_shelf@N'], front=['tub', 'low_crates'], fill=.6),
         'shop_floor': room(['counter'], corners=['jar_shelf'], walls=['jar_shelf@N', 'jar_shelf@W', 'jar_shelf@N'], front=['low_crates', 'tub'], fill=.62), 'storeroom': STORE, 'bedroom': BED},
        dict(rug={'shop_floor': 1.0, 'bedroom': 1.0}, sides={'laboratory': {'N': ['shelf_bottles_m@1.15', 'home_herb_rail', 'shelf_herbs_m@1.15'], 'W': ['home_herb_rail', 'shelf_bottles_m@1.15', 'shelf_herbs_m@1.15']}, 'shop_floor': {'N': ['shelf_bottles_m@1.15', 'home_herb_rail'], 'W': ['shelf_herbs_m@1.15']}, 'storeroom': STOREWALL, 'bedroom': BEDWALL})),
    'tailor': ('The tailor: loom and spinning wheel at the back, bolts of cloth as blocks of colour, a cutting table, the mirror in the fitting corner.', {},
        {'loom_room': room(stations=['loom', 'spinning_wheel'], corners=['cloth_shelf'], walls=['cloth_shelf@N', 'cloth_bolts@W', 'cloth_shelf@W', 'cloth_bolts@N'], group=[{'tag': 'work_table', 'from_cells': 12}], front=['baskets', 'low_crates', 'baskets'], fill=.62),
         'fitting_room': room(corners=['cloth_shelf'], walls=['mirror@N', 'cloth_shelf@N', 'cloth_bolts@W', 'cloth_shelf@W'], group=[{'tag': 'reading_chair'}], front=['dress_form', 'baskets'], fill=.66),
         'shop_floor': room(['counter'], corners=['cloth_shelf'], walls=['cloth_shelf@N', 'cloth_shelf@W', 'cloth_bolts@N', 'cloth_shelf@N'], front=['dress_form', 'baskets', 'dress_form'], fill=.64), 'bedroom': BED},
        dict(rug={'fitting_room': 1.0, 'shop_floor': 1.0, 'bedroom': 1.0}, sides={'fitting_room': {'N': ['tapestry_m@0.6', 'portrait_woman_m@1.1'], 'W': ['tapestry_m@0.6']}, 'loom_room': {'N': ['home_coat_hooks', 'tapestry_m@0.6'], 'W': ['home_coat_hooks']}, 'shop_floor': {'N': ['home_coat_hooks'], 'W': ['tapestry_m@0.6']}, 'bedroom': BEDWALL})),
    'bowyer': ('The bowyer: the long fletching bench by the fire, staves and bows along the walls, a target to try them on.', {},
        {'workshop': room(['stove'], stations=['fletching_bench'], corners=['log_pile', 'rope_shelf'], walls=['log_pile@N', 'target@W@far', 'rope_shelf@N', 'log_pile@W', 'grain_sacks@W'], group=[{'tag': 'workbench', 'from_cells': 14}], front=['low_crates', 'baskets', 'rope_coil'], fill=.6),
         'shop_floor': room(['counter'], corners=['weapon_rack'], walls=['weapon_rack@N', 'rope_shelf@W', 'weapon_rack@W', 'rope_shelf@N'], front=['low_crates', 'grain_barrel'], fill=.62), 'bedroom': BED},
        dict(rug={'shop_floor': 1.0, 'bedroom': 1.0}, sides={'workshop': {'N': ['home_bow_wall', 'home_tool_wall@0'], 'W': ['home_bow_wall', 'home_tool_wall@0']}, 'shop_floor': {'N': ['skull_mounted_m@1.2', 'home_bow_wall'], 'W': ['skull_mounted_m@1.2']}, 'bedroom': BEDWALL})),
    'carpenter': ('The carpenter: two big benches in the middle, planks and logs along the back, a wall of tools.', {},
        {'workshop': room(rows=['workbench', 'workbench'], corners=['log_pile'], walls=['timber_stack@N', 'log_pile@W', 'timber_stack@W', 'crate_stack@N', 'log_pile@N'], front=['low_crates', 'barrow', 'low_crates', 'rope_coil'], fill=.6),
         'shop_floor': room(['counter'], corners=['shelf'], walls=['desk@N', 'shelf@N', 'crate_stack@W', 'shelf@W'], then=[seat], front=['low_crates', 'grain_barrel'], fill=.62), 'storeroom': STORE, 'bedroom': BED},
        dict(rug={'shop_floor': 1.0, 'bedroom': 1.0}, sides={'workshop': {'N': ['home_tool_wall@0', 'home_tool_wall@0', 'home_tool_wall@0'], 'W': ['home_tool_wall@0', 'home_tool_wall@0']}, 'shop_floor': {'N': ['clock_m@1.1', 'shelf_plain_m@1.2'], 'W': ['shelf_plain_m@1.2']}, 'storeroom': STOREWALL, 'bedroom': BEDWALL})),
    'provisioner': ("The provisioner, the town's food shop: tables of fruit and roots, casks and sacks, herbs and strings hanging over the counter.", dict(layout=[{'type': 'shop_floor', 'min_cells': 12, 'count': 1}, UP], wing_room='storeroom', shut=['bedroom']),
        {'shop_floor': room(['counter'], rows=['goods_table', 'goods_table'], corners=['jar_shelf', 'cask_rack'], walls=['cask_rack@W', 'jar_shelf@N', 'grain_sacks@N@far', 'hutch@W', 'grain_sacks@W@far', 'jar_shelf@W'], front=['baskets', 'grain_barrel', 'baskets', 'baskets', 'grain_barrel', 'baskets'], fill=.72),
         'storeroom': STORE, 'bedroom': BED},
        dict(sides={'shop_floor': {'N': ['home_herb_rail', 'shelf_herbs_m@1.15', 'home_herb_rail'], 'W': ['home_herb_rail', 'shelf_bottles_m@1.15', 'home_herb_rail']}, 'storeroom': STOREWALL, 'bedroom': BEDWALL})),
    'fishmonger': ('The fishmonger: tubs of fish on a stone floor, nets and rope, salt in sacks and barrels.', dict(floor='flagstone'),
        {'fish_stall': room(['counter'], corners=['rope_shelf'], walls=['cask_rack@N', 'grain_sacks@W', 'rope_shelf@W', 'crate_stack@N'], rows=['fish_table'], front=['tub', 'net_heap', 'tub', 'rope_coil', 'grain_barrel'], fill=.66), 'storeroom': STORE},
        dict(sides={'fish_stall': {'N': ['home_coat_hooks', 'shelf_plain_m@1.2'], 'W': ['home_tool_wall@0']}, 'storeroom': STOREWALL})),
    'shipwright': ('The shipwright: a long floor for planks and ribs, benches, tar and rope.', {},
        {'slipway': room(group=[{'tag': 'hull'}], rows=['workbench', 'workbench'], corners=['timber_stack', 'log_pile'], walls=['timber_stack@N', 'timber_stack@W', 'log_pile@N', 'crate_stack@W', 'timber_stack@N'], front=['rope_coil', 'net_heap', 'low_crates', 'rope_coil', 'tub'], fill=.5),
         'workshop': room(['stove'], group=[{'tag': 'work_table'}], corners=['rope_shelf'], walls=['rope_shelf@N', 'log_pile@W', 'crate_stack@N'], front=['rope_coil', 'low_crates'], fill=.6), 'storeroom': STORE},
        dict(sides={'slipway': {'N': ['home_tool_wall@0', 'home_tool_wall@0', 'lantern_wall_m@1.3'], 'W': ['home_tool_wall@0', 'lantern_wall_m@1.3']}, 'workshop': {'N': ['home_tool_wall@0'], 'W': ['home_tool_wall@0']}, 'storeroom': STOREWALL})),
    'jeweler': ('The jeweller: one bright bench in a dark, rich room; the vault behind.', {},
        {'jewel_bench': room(['counter'], corners=['bookshelf'], walls=['desk@N', 'strongbox@W', 'bookshelf@N', 'strongbox@N'], then=[seat], group=[{'tag': 'reading_chair'}], front=['floor_light'], fill=.6),
         'vault': room(corners=['strongbox'], walls=['open_chest@N', 'strongbox@W', 'strongbox@N', 'open_chest@W'], fill=.6), 'bedroom': BED},
        dict(dressing={'rich': 1}, rug={'jewel_bench': 1.0, 'bedroom': 1.0}, sides={'jewel_bench': {'N': ['portrait_man_m@1.1', 'clock_m@1.1', 'portrait_woman_m@1.1'], 'W': ['tapestry_m@0.6', 'portrait_woman_m@1.1']}, 'bedroom': BEDWALL})),
    'scribe': ('The scribe: a writing desk among walls of books, and a chair to read in.', {},
        {'scriptorium': room(stations=['scribe_table'], corners=['bookshelf'], walls=['bookshelf@N', 'bookshelf@W', 'desk@N@far', 'bookshelf@N', 'bookshelf@W'], then=[seat, {'tag': 'reading_chair', 'at': 'nook', 'of': 'bookshelf'}], front=['low_crates', 'floor_light', 'baskets'], fill=.64),
         'library': room(corners=['bookshelf'], walls=['bookshelf@N', 'bookshelf@W', 'bookshelf@N', 'bookshelf@W'], group=[table(2, False)], then=[{'tag': 'reading_chair', 'at': 'nook', 'of': 'bookshelf'}], front=['floor_light'], fill=.66), 'bedroom': BED},
        dict(rug={'scriptorium': 1.0, 'library': 1.0, 'bedroom': 1.0}, sides={'scriptorium': {'N': ['map_m@1.1', 'clock_m@1.1', 'portrait_man_m@1.1'], 'W': ['tapestry_m@0.6']}, 'library': {'N': ['portrait_man_m@1.1'], 'W': ['tapestry_m@0.6']}, 'bedroom': BEDWALL})),
    'bank': ('The bank: the counting hall with its counters and the ledger desk under a tall lamp, the vault of chests behind.', dict(floor='flagstone'),
        {'counting_room': room(['counter'], corners=['bookshelf', 'strongbox'], walls=['desk@N', 'bookshelf@N', 'strongbox@W', 'bookshelf@W', 'bench@W@far'], then=[seat], front=['floor_light', 'floor_light'], fill=.5),
         'vault': room(corners=['strongbox', 'open_chest'], walls=['open_chest@N', 'strongbox@W', 'strongbox@N', 'open_chest@W', 'strongbox@N'], fill=.62), 'office': OFFICE,
         'guard_room': room(group=[table(2, False)], corners=['weapon_rack', 'armour_figure'], walls=['weapon_rack@N', 'armour_figure@W'], fill=.6)},
        dict(dressing={'rich': 1}, rug={'counting_room': 1.0, 'office': 1.0}, sides={'counting_room': {'N': ['portrait_man_m@1.1', 'clock_m@1.1', 'portrait_man_m@1.1'], 'W': ['tapestry_m@0.6', 'portrait_woman_m@1.1', 'tapestry_m@0.6']}, 'office': {'N': ['portrait_man_m@1.1'], 'W': ['clock_m@1.1']}, 'guard_room': {'N': ['shield_swords_m@1.1'], 'W': ['shield_swords_m@1.1']}, 'vault': {'N': ['lantern_wall_m@1.3'], 'W': ['lantern_wall_m@1.3']}})),
    'barracks': ('The barracks: beds in rows with a chest at each foot, the guards at their dice, shields and spears in rows.', dict(floor='flagstone'),
        {'barracks_room': room(['hearth'], corners=['armour_figure'], rows=['row_bunk'] * 4, row_twice=48, walls=['weapon_rack@N', 'chest@W', 'chest@N', 'armour_figure@W'], open=[], front=['low_crates', 'grain_barrel'], fill=.62),
         'guard_room': room(group=[{'tag': 'gaming_table', 'seat': 'chair', 'seats': 3}], corners=['weapon_rack', 'cask_rack'], walls=['weapon_rack@N', 'cask_rack@W', 'desk@N'], front=['grain_barrel', 'low_crates'], fill=.62),
         'armoury_hall': room(rows=['display_swords'], corners=['armour_figure'], walls=['weapon_rack@N', 'armour_figure@W', 'steel_bars@N', 'armour_figure@N'], front=['training_dummy', 'low_crates'], fill=.6)},
        dict(dressing={'poor': 1, 'common': 2}, sides={'barracks_room': {'N': ['shield_swords_m@1.1', 'home_coat_hooks', 'shield_swords_m@1.1'], 'W': ['shield_swords_m@1.1', 'home_coat_hooks', 'shield_swords_m@1.1']}, 'guard_room': {'N': ['shield_swords_m@1.1'], 'W': ['home_spear_wall']}, 'armoury_hall': {'N': ['home_blade_wall', 'home_spear_wall'], 'W': ['shield_swords_m@1.1', 'home_blade_wall']}})),
    'jail': ('The jail: the guard at his table by the torch, behind bars straw and chains.', dict(floor='flagstone'),
        {'guard_room': room(group=[{'tag': 'gaming_table', 'seat': 'chair', 'seats': 2}], corners=['weapon_rack', 'armour_figure'], walls=['weapon_rack@N', 'strongbox@W', 'cask_rack@N'], front=['grain_barrel'], fill=.6), 'office': OFFICE,
         'dungeon_cells': room(stations=['straw_bed', 'straw_bed', 'barrel'], corners=['straw_bed'], walls=['hay_bales@N'], front=['tub', 'hay_low'], fill=.45)},
        dict(dressing={'poor': 1}, sides={'guard_room': {'N': ['torch_wall_m@1.2', 'shield_swords_m@1.1'], 'W': ['torch_wall_m@1.2', 'home_coat_hooks']}, 'dungeon_cells': {'N': ['shackles_m@1.0', '', 'shackles_m@1.0'], 'W': ['shackles_m@1.0', 'torch_wall_m@1.2']}, 'office': {'N': ['portrait_man_m@1.1'], 'W': ['clock_m@1.1']}})),
    'hospital': ('The hospital: clean beds in rows, a herb wall, the kettle on the fire.', {},
        {'apothecary': room(stations=['cauldron'], corners=['jar_shelf'], walls=['jar_shelf@N', 'jar_shelf@W', 'jar_shelf@N'], front=['baskets', 'baskets'], fill=.62), 'office': OFFICE, 'bedroom': BED,
         'sick_ward': room(['hearth'], stations=['sickbed'] * 4, rows=['ward_bed'] * 4, corners=['jar_shelf'], walls=['washstand@N', 'washstand@W', 'jar_shelf@N', 'nightstand@W', 'nightstand@N'], front=['baskets', 'tub'], fill=.6)},
        dict(dressing={'common': 1}, rug={'sick_ward': 1.0, 'office': 1.0, 'bedroom': 1.0}, sides={'sick_ward': {'N': ['shelf_herbs_m@1.15', 'home_herb_rail', 'shelf_bottles_m@1.15'], 'W': ['shelf_herbs_m@1.15', 'home_herb_rail']}, 'apothecary': {'N': ['home_herb_rail', 'shelf_bottles_m@1.15'], 'W': ['shelf_herbs_m@1.15', 'home_herb_rail']}, 'office': {'N': ['portrait_woman_m@1.1'], 'W': ['clock_m@1.1']}, 'bedroom': BEDWALL})),
    'brothel': ('The parlour house: velvet chairs round low tables, tapestries and portraits, music and warm lamps.', {},
        {'parlour': room(['hearth'], group=[{'tag': 'gaming_table', 'seat': 'chair', 'seats': 3}], corners=['cask_rack', 'floor_light'], walls=['couch@N', 'hutch@W', 'couch@W', 'cask_rack@N', 'couch@N'], by_fire=['reading_chair', 'reading_chair'], front=['floor_light', 'floor_light'], fill=.55),
         'kitchen': room(['stove'], group=[{'tag': 'kitchen_table'}], corners=['hutch'], walls=['hutch@N', 'jar_shelf@W', 'cask_rack@N'], front=['grain_barrel', 'baskets'], fill=.7), 'boudoir': BED},
        dict(dressing={'rich': 1}, rug={'parlour': 1.0, 'boudoir': 1.0}, sides={'parlour': {'N': ['tapestry_m@0.6', 'portrait_woman_m@1.1', 'tapestry_m@0.6'], 'W': ['portrait_woman_m@1.1', 'tapestry_m@0.6', 'portrait_man_m@1.1']}, 'kitchen': {'N': ['home_herb_rail'], 'W': ['shelf_herbs_m@1.15']}, 'boudoir': BEDWALL})),
    'stables': ('The stables: stalls along the walls with hay and water, the tack room with its hooks, an office.', dict(floor='flagstone'),
        {'tack_room': room(corners=['saddle_rack', 'chest'], walls=['saddle_rack@N', 'chest@W', 'grain_sacks@N', 'saddle_rack@W'], front=['grain_barrel', 'low_crates'], fill=.62), 'office': OFFICE, 'hayloft': room(corners=['hay_bales'], walls=['hay_bales@N', 'hay_bales@W', 'hay_bales@N', 'hay_bales@W'], front=['hay_low'], fill=.5)},
        dict(sides={'stalls': {'N': ['lantern_wall_m@1.3', '', 'home_coat_hooks'], 'W': ['lantern_wall_m@1.3', '', 'home_tool_wall@0']}, 'tack_room': {'N': ['home_coat_hooks', 'home_tool_wall@0'], 'W': ['home_coat_hooks']}, 'office': {'N': ['clock_m@1.1'], 'W': ['portrait_man_m@1.1']}})),
    'warehouse': ('The warehouse: crates, casks and sacks in high rows, lanes between them, the office in its corner.', dict(floor='flagstone'),
        {'warehouse_floor': room(rows=['isle_crates', 'isle_sacks', 'isle_crates', 'isle_crates'], corners=['crate_stack'], walls=['crate_stack@N', 'cask_rack@W', 'grain_sacks@N', 'crate_stack@W', 'crate_stack@N', 'grain_sacks@W', 'crate_stack@N', 'crate_stack@W'], middle=['isle_crates', 'isle_sacks', 'isle_crates', 'isle_crates'], front=['low_crates', 'grain_barrel', 'rope_coil', 'low_crates', 'grain_barrel', 'barrow'], fill=.6), 'office': OFFICE},
        dict(sides={'warehouse_floor': {'N': ['lantern_wall_m@1.3', '', 'shelf_plain_m@1.2'], 'W': ['lantern_wall_m@1.3', '', 'home_tool_wall@0']}, 'office': {'N': ['clock_m@1.1'], 'W': ['shelf_plain_m@1.2']}})),
    'shack': ("A poor man's one room: bed, fire, table.", dict(layout=[{'type': 'living_room', 'min_cells': 6, 'count': 1}]),
        {'living_room': room(['stove'], one_room=['straw_bed'], group=[{'tag': 'table', 'seat': 'chair', 'seats': 1}], corners=['shelf', 'grain_sacks'], walls=['shelf@N', 'grain_sacks@W'], front=['baskets', 'grain_barrel'], fill=.7)},
        dict(dressing={'poor': 1}, sides={'living_room': {'N': ['home_herb_rail', 'home_coat_hooks'], 'W': ['shelf_plain_m@1.2']}})),
    'warriors_guild': ("The warriors' guild: a hall to train in, spears and shields in rows, the hall of arms.", dict(floor='flagstone'),
        {'training_hall': room(['hearth'], stations=['training_dummy'], around={'of': 'ring', 'tag': 'arena_bench', 'gap': 1}, corners=['armour_figure'], walls=['stand_flag@N', 'weapon_rack@N', 'armour_figure@W', 'weapon_rack@W', 'bench@N@far', 'weapon_rack@N', 'bench@W@far'], front=['low_crates', 'floor_light', 'floor_light'], fill=.45),
         'armoury_hall': room(rows=['display_swords'], corners=['armour_figure'], walls=['weapon_rack@N', 'armour_figure@W', 'steel_bars@N', 'chest@W'], front=['low_crates'], fill=.6), 'office': OFFICE, 'bunk_room': room(stations=['bunk', 'bunk'], corners=['wardrobe'], walls=['chest@N', 'chest@W', 'weapon_rack@N'], fill=.62)},
        dict(dressing={'common': 1}, rug={'office': 1.0}, sides={'training_hall': {'N': ['shield_swords_m@1.1', 'skull_mounted_m@1.2', 'shield_swords_m@1.1', 'tapestry_m@0.6'], 'W': ['shield_swords_m@1.1', 'tapestry_m@0.6', 'skull_mounted_m@1.2']}, 'armoury_hall': {'N': ['home_blade_wall', 'home_spear_wall'], 'W': ['home_blade_wall']}, 'office': {'N': ['portrait_man_m@1.1'], 'W': ['shield_swords_m@1.1']}})),
    'mages_guild': ("The mages' guild: walls of books, the enchanter's and the scribe's table, a cauldron.", {},
        {'library': room(corners=['bookshelf'], walls=['bookshelf@N', 'bookshelf@W', 'bookshelf@N', 'bookshelf@W', 'bookshelf@N', 'bookshelf@W', 'bookshelf@N'], rows=['study_table'] * 3, row_gap=3, row_twice=80, row_bench='dining_bench', then=[{'tag': 'reading_chair', 'at': 'nook', 'of': 'bookshelf'}], front=['floor_light', 'floor_light', 'floor_light'], fill=.5),
         'laboratory': room(stations=['cauldron', 'enchanter_table', 'scribe_table'], corners=['jar_shelf', 'bookshelf'], walls=['jar_shelf@N', 'bookshelf@W', 'jar_shelf@W'], front=['floor_light', 'low_crates'], fill=.6),
         'scriptorium': room(corners=['bookshelf'], walls=['desk@N', 'bookshelf@N', 'bookshelf@W', 'bookshelf@N'], then=[seat], front=['floor_light'], fill=.6), 'office': OFFICE},
        dict(dressing={'rich': 1}, rug={'library': 1.0, 'office': 1.0, 'scriptorium': 1.0}, sides={'library': {'N': ['tapestry_m@0.6', 'portrait_man_m@1.1'], 'W': ['tapestry_m@0.6', 'portrait_woman_m@1.1']}, 'laboratory': {'N': ['shelf_bottles_m@1.15', 'shelf_herbs_m@1.15'], 'W': ['shelf_bottles_m@1.15']}})),
    'rangers_guild': ("The rangers' guild: a log hall with targets at its far end, bows, skulls and a fire.", {},
        {'archery_range': room(['hearth'], stations=['target', 'target'], rows=['study_table'] * 3, row_gap=3, row_twice=130, row_bench='dining_bench', corners=['weapon_rack', 'log_pile'], walls=['weapon_rack@N', 'bench@W', 'log_pile@N', 'weapon_rack@W', 'bench@N@far'], front=['baskets', 'low_crates', 'grain_barrel'], fill=.42),
         'workshop': room(group=[{'tag': 'workbench'}], corners=['rope_shelf'], walls=['log_pile@N', 'rope_shelf@W', 'rope_shelf@N'], front=['rope_coil', 'low_crates'], fill=.6), 'office': OFFICE, 'bunk_room': room(stations=['bunk', 'bunk'], corners=['wardrobe'], walls=['chest@N', 'chest@W'], fill=.62)},
        dict(dressing={'common': 1}, rug={'office': 1.0}, sides={'archery_range': {'N': ['skull_mounted_m@1.2', 'home_bow_wall', 'skull_mounted_m@1.2', 'home_herb_rail'], 'W': ['skull_mounted_m@1.2', 'home_bow_wall']}, 'workshop': {'N': ['home_tool_wall@0'], 'W': ['home_bow_wall']}, 'office': {'N': ['skull_mounted_m@1.2'], 'W': ['tapestry_m@0.6']}})),
    'manor': ('A manor: a hall with a great fire and a long table, a library corner, the kitchen apart.', dict(shut=['bedroom']),
        {'living_room': room(['hearth'], beside=['log_pile'], group=[table(4)], corners=['bookshelf', 'hutch'], rows=['long_board'] * 2, rows_from=95, row_gap=3, row_bench='dining_bench', walls=['bookshelf@N', 'hutch@W', 'bookshelf@N', 'desk@W', 'couch@N'], then=[seat, {'tag': 'reading_chair', 'at': 'nook', 'of': 'bookshelf'}], by_fire=['reading_chair'], front=['floor_light', 'floor_light'], fill=.55),
         'kitchen': room(['stove'], group=[{'tag': 'kitchen_table'}], corners=['hutch'], walls=['hutch@N', 'jar_shelf@W', 'cask_rack@N', 'grain_sacks@W'], front=['grain_barrel', 'baskets', 'baskets'], fill=.7), 'storeroom': STORE, 'bedroom': BED},
        dict(dressing={'rich': 1}, rug={'living_room': 1.0, 'bedroom': 1.0}, sides={'living_room': {'N': ['portrait_man_m@1.1', 'tapestry_m@0.6', 'portrait_woman_m@1.1', 'clock_m@1.1'], 'W': ['tapestry_m@0.6', 'portrait_woman_m@1.1', 'tapestry_m@0.6']}, 'kitchen': {'N': ['home_herb_rail', 'shelf_herbs_m@1.15'], 'W': ['shelf_bottles_m@1.15', 'home_herb_rail']}, 'storeroom': STOREWALL, 'bedroom': BEDWALL})),
}
CHAPEL = {'N': ['tapestry_m@0.6', 'floor_light_m', 'tapestry_m@0.6'], 'W': ['tapestry_m@0.6', 'floor_light_m', 'tapestry_m@0.6']}
T['temple'] = ('The temple: pews on both sides of the way, candles, books and hangings.', dict(floor='flagstone'),
               {'nave': room(['altar'], aisle=[{'tag': 'pew_row', 'first': 3, 'step': 2, 'pairs': 5, 'deep': 2}, {'tag': 'column', 'first': 3, 'step': 4, 'pairs': 3, 'out': 4, 'facing': 2}], corners=['stand_flag', 'floor_light'], walls=['floor_light@N', 'bookshelf@W', 'floor_light@W', 'floor_light@N'], front=['floor_light', 'floor_light'], fill=.6),
                'sacristy': room(corners=['wardrobe', 'bookshelf'], walls=['desk@N', 'chest@W', 'bookshelf@N'], then=[seat], front=['baskets'], fill=.6), 'bedroom': BED},
               dict(rug={'sacristy': 1.0, 'nave': 2.0}, sides={'nave': CHAPEL, 'sacristy': {'N': ['portrait_man_m@1.1'], 'W': ['shelf_bottles_m@1.15']}, 'bedroom': BEDWALL}))
T['fighting_pit'] = ('The fighting pit: the ring in the middle of the arena with benches round it, a taproom beside it.', dict(floor='flagstone'),
                     {'arena': room(around={'of': 'ring', 'tag': 'arena_bench', 'gap': 1, 'corner': 'floor_light'}, corners=['armour_figure', 'weapon_rack'], walls=['bench@N', 'bench@W', 'weapon_rack@N', 'bench@N', 'bench@W', 'cask_rack@N@far'], front=['grain_barrel', 'low_crates', 'bucket'], fill=.7),
                      'taproom': room(['bar_counter'], group=[{'tag': 'gaming_table', 'seat': 'chair', 'seats': 3}], corners=['cask_rack', 'keg'], walls=['keg@N', 'shelf@W', 'keg@W'], front=['grain_barrel', 'low_crates'], fill=.6),
                      'guard_room': T['jail'][2]['guard_room'], 'storeroom': STORE},
                     dict(dressing={'poor': 1}, sides={'arena': {'N': ['torch_wall_m@1.2', 'shield_swords_m@1.1', 'skull_mounted_m@1.2', 'torch_wall_m@1.2'], 'W': ['torch_wall_m@1.2', 'shield_swords_m@1.1', 'skull_mounted_m@1.2']},
                          'taproom': {'N': ['skull_mounted_m@1.2'], 'W': ['shield_swords_m@1.1']}, 'guard_room': {'N': ['shield_swords_m@1.1'], 'W': ['home_coat_hooks']}, 'storeroom': STOREWALL}))
GUEST = {**BED, 'walls': ['washstand@W']}
T['inn'] = ('The coaching inn: the bar and the fire, tables for many, the rooms above.', {},
            {'taproom': room(['bar_counter'], beside=['hearth'], group=[{'tag': 'round_table', 'seat': 'chair', 'seats': 3}, table(3)], corners=['cask_rack', 'hutch'], walls=['hearth@N', 'cask_rack@N', 'hutch@W', 'hutch@N'], front=['grain_barrel', 'grain_barrel', 'low_crates'], fill=.6),
             'dining_room': room(group=[{'tag': 'round_table', 'seat': 'chair', 'seats': 3}], corners=['hutch'], walls=['hutch@N', 'couch@W'], middle=['reading_table', 'floor_light'], isle_cells=10, front=['low_crates'], fill=.6),
             'kitchen': T['brothel'][2]['kitchen'], 'cellar_store': STORE, 'guest_room': GUEST},
            dict(rug={'guest_room': 1.0, 'taproom': 1.0}, sides={'dining_room': {'N': ['portrait_man_m@1.1', 'tapestry_m@0.6'], 'W': ['skull_mounted_m@1.2']}, 'taproom': {'N': ['portrait_man_m@1.1', 'skull_mounted_m@1.2', 'clock_m@1.1'], 'W': ['tapestry_m@0.6', 'skull_mounted_m@1.2']}, 'kitchen': {'N': ['home_herb_rail'], 'W': ['shelf_herbs_m@1.15']}, 'cellar_store': STOREWALL, 'guest_room': BEDWALL}))
T['castle'] = ('The castle: the long tables of the great hall, the throne at the end of its carpet, the guards, the great kitchen.', dict(floor='flagstone'),
               {'great_hall': room(['hearth'], rows=['long_board'] * 3, row_gap=3, row_twice=90, row_bench='dining_bench', corners=['armour_figure', 'floor_light'], walls=['hutch@N', 'armour_figure@W', 'floor_light@N', 'cask_rack@W', 'armour_figure@N', 'floor_light@W'], front=['floor_light', 'floor_light', 'floor_light'], fill=.5),
                'throne_room': room(['throne'], aisle=[{'tag': 'column', 'first': 1, 'step': 4, 'pairs': 4, 'out': 1, 'facing': 2}, {'tag': 'floor_light', 'first': 3, 'step': 4, 'pairs': 3, 'out': 1}], corners=['stand_flag', 'stand_flag', 'armour_figure'], walls=['armour_figure@N', 'floor_light@N', 'armour_figure@W', 'floor_light@W'], front=['floor_light', 'floor_light'], fill=.4),
                'gatehouse': T['barracks'][2]['guard_room'], 'armoury_hall': {**T['warriors_guild'][2]['armoury_hall'], 'may_move': False}, 'kitchen': T['manor'][2]['kitchen'], 'treasury': T['jeweler'][2]['vault'], 'storeroom': STORE, 'royal_chambers': BED},
               dict(dressing={'rich': 1}, rug={'royal_chambers': 1.0, 'throne_room': 2.0}, sides={'great_hall': {'N': ['tapestry_m@0.6', 'shield_swords_m@1.1', 'tapestry_m@0.6', 'skull_mounted_m@1.2'], 'W': ['tapestry_m@0.6', 'shield_swords_m@1.1', 'tapestry_m@0.6']},
                    'throne_room': {'N': ['tapestry_m@0.6', 'portrait_man_m@1.1', 'tapestry_m@0.6'], 'W': ['tapestry_m@0.6', 'portrait_woman_m@1.1', 'tapestry_m@0.6']}, 'gatehouse': {'N': ['shield_swords_m@1.1'], 'W': ['home_spear_wall']},
                    'armoury_hall': {'N': ['shield_swords_m@1.1', 'home_spear_wall'], 'W': ['shield_swords_m@1.1']}, 'kitchen': {'N': ['home_herb_rail', 'shelf_herbs_m@1.15'], 'W': ['shelf_bottles_m@1.15']}, 'storeroom': STOREWALL}))
for _t in ('mages_guild', 'temple', 'warriors_guild', 'rangers_guild', 'jail', 'hospital', 'stables', 'bank', 'barracks', 'brothel', 'jeweler', 'scribe', 'villa_'):  # (what is left over is one more room of the house)
    if _t in T:
        T[_t][2].setdefault('storeroom', T[_t][2].get({'mages_guild': 'library', 'temple': 'sacristy', 'warriors_guild': 'armoury_hall', 'rangers_guild': 'workshop', 'jeweler': 'jewel_bench', 'scribe': 'library'}.get(_t, ''), STORE))
T['villa'] = ('A villa: the hall of a manor with a library beside it.', T['manor'][1], {**{k: v for k, v in T['manor'][2].items() if k != 'storeroom'}, 'library': T['scribe'][2]['library']},
              {**T['manor'][3], 'sides': {**T['manor'][3]['sides'], 'library': {'N': ['portrait_man_m@1.1'], 'W': ['tapestry_m@0.6']}}})
T['manor'][2]['library'] = T['scribe'][2]['library']
T['manor'][3]['sides'].setdefault('library', {'N': ['portrait_man_m@1.1'], 'W': ['tapestry_m@0.6']})
T['trader_yard'], T['storehouse'] = T['warehouse'], ('A storehouse.', {}, {'storeroom': STORE}, {'sides': {'storeroom': STOREWALL}})


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import furnish_sets
for _t, _rooms in furnish_sets.SETS.items():
    T[_t][2].update(_rooms)
for (_t, _r), _sets in furnish_sets.WALLS.items():
    T[_t][2][_r] = {**{a: b for a, b in T[_t][2][_r].items() if a not in ('walls', 'corners', 'front', 'group')}, 'sets': _sets, 'small': []}
INSTEAD = furnish_sets.INSTEAD
PIECES.update(furnish_sets.PIECES)
for _k, _v in furnish_sets.MODELS.items():
    MODELS[_k] = _v


def main():
    have = {f[:-4] for f in os.listdir(os.path.join(ROOT, 'assets/world3d/kit')) if f.endswith('.glb')}
    ask = sys.argv[1:] or list(T)
    for t in ask:
        about, more, rooms, clutter = T[t]
        if t in OPEN:
            more = {'wing_room': OPEN[t][0], 'shut': ['bedroom'] + OPEN[t][1], **more}
        rooms = {r: {**w, 'may_move': True} if set(w['focal'] if 'focal' in w else []) & {'hearth', 'stove', 'bar_counter', 'altar', 'throne'} else w for r, w in rooms.items()}
        first = {'castle': ['throne_room', 'great_hall', 'kitchen'], 'temple': ['nave'], 'manor': ['living_room', 'kitchen'], 'villa': ['living_room', 'kitchen'], 'inn': ['taproom', 'kitchen'], 'mages_guild': ['laboratory'], 'alchemist': ['shop_floor'], 'tailor': ['shop_floor'], 'bank': ['counting_room'], 'jeweler': ['jewel_bench'], 'bowyer': ['shop_floor'], 'carpenter': ['shop_floor'], 'fishmonger': ['fish_stall'], 'provisioner': ['shop_floor']}.get(t)
        for r, n in (('laboratory', {'mages_guild': 'enchanter_table'}.get(t, 'alchemist_table')), ('loom_room', 'loom')) + ((('workshop', 'fletching_bench'),) if t == 'bowyer' else ()):
            if r in rooms:
                rooms[r] = {**rooms[r], 'may_move': True, 'needs': [n]}
        more = {**more, **{'mages_guild': {'instead': {'storeroom': 'library'}, 'once': {'laboratory': 'library'}}, 'provisioner': {'biggest': 'shop_floor'}, 'bowyer': {'once': {'workshop': 'shop_floor'}}, 'inn': {'upstairs': {'guest_room': 'dining_room'}, 'once': {'guest_room': 'dining_room'}}, 'temple': {'once': {'nave': 'sacristy'}},
                           'castle': {'instead': {'dungeon_cells': 'kitchen', 'barracks_room': 'great_hall'}, 'once': {'throne_room': 'great_hall'}}, 'manor': {'once': {'bedroom': 'library'}}, 'villa': {'once': {'bedroom': 'library'}}, 'brothel': {'once': {'boudoir': 'parlour'}}}.get(t, {})}
        more = {**more, 'merge': True, **furnish_sets.MORE.get(t, {})}
        if t in INSTEAD:
            more = {**more, 'instead': {**more.get('instead', {}), **INSTEAD[t]}}
        if first:
            more = {**more, 'move_all': first}
        for r in rooms:
            if 'counter' in rooms[r].get('focal', []) and 'sets' in rooms[r]:  # (it stands before a far wall)
                rooms[r] = {**rooms[r], 'may_move': True, 'needs': ['counter']}
        for (a, r), (tag, n) in MIDDLE.items():
            if a == t and 'sets' not in rooms.get(r, {'sets': 1}):
                rooms = {**rooms, r: {**rooms[r], 'middle': [tag] * 4, 'isle_cells': n}}
        for r, tags in (('bedroom', ['reading_table', 'reading_chair', 'chest_low']), ('guest_room', ['reading_table', 'chest_low']), ('office', ['reading_table', 'reading_chair'])):
            if r in rooms and 'middle' not in rooms[r] and 'sets' not in rooms[r]:  # (a big one is not left bare)
                rooms[r] = {**rooms[r], 'middle': tags, 'isle_cells': 10}
        for r in rooms:  # (what stands free in a wing that has no wall of its own)
            o = {'kitchen': ['goods_table', 'work_table', 'low_crates', 'goods_table'], 'living_room': ['table', 'reading_chair', 'floor_light'], 'library': ['work_table', 'reading_chair', 'table', 'floor_light'], 'storeroom': ['isle_crates', 'isle_sacks', 'isle_crates', 'low_crates'],
                 'workshop': ['workbench', 'work_table', 'low_crates'], 'cellar_store': ['isle_crates', 'isle_sacks', 'low_crates'], 'sacristy': ['table', 'reading_chair'], 'laboratory': ['floor_light', 'low_crates'], 'loom_room': ['cloth_table', 'dress_form', 'baskets'], 'fitting_room': ['dress_form', 'cloth_table', 'dress_form'], 'shop_floor': ['goods_table', 'low_crates'], 'office': ['table', 'reading_chair'], 'bedroom': ['reading_chair', 'chest_low', 'floor_light'], 'guest_room': ['chest_low', 'reading_chair', 'floor_light'], 'armoury_hall': ['display_swords', 'training_dummy', 'display_swords']}.get(r)
            if o and 'sets' not in rooms[r]:
                rooms[r] = {**rooms[r], 'open': [q for q in o if q in PIECES or q in ('table', 'training_dummy')]}
        for r, s in clutter.get('sides', {}).items():  # (what is not modelled is left out)
            clutter['sides'][r] = {w: [n for n in l if n == '' or n.split('@')[0] in have] for w, l in s.items()}
        used = json.dumps(rooms) + '"floor_light"'
        plan = {'about': about, 'max_room_cells': 400, 'hall_full': True, **more, 'rooms': rooms, 'pieces': {k: v for k, v in PIECES.items() if '"%s' % k in used},
                'clutter': {'rug': {}, 'floor': {}, 'walls': {}, **clutter}}
        s = json.dumps(plan, ensure_ascii=False, indent='\t')
        s = re.sub(r'\[[^\[\]{}]*\]', lambda m: re.sub(r'\s*\n\s*', ' ', m.group(0)).replace('[ ', '[').replace(' ]', ']'), s)
        open(os.path.join(ROOT, 'data/world3d/furnish', t + '.json'), 'w', encoding='utf-8', newline='\n').write(s + '\n')
    for t, after in furnish_sets.AFTER.items():
        used = json.dumps(after)
        plan = {'about': 'Laid out as approved; the walls are lined afterwards.', 'after': after, 'rooms': {}, 'shut': ['guest_room', 'kitchen', 'bedroom'], 'pieces': {k: v for k, v in PIECES.items() if '"%s"' % k in used},
                'clutter': {'rug': {'guest_room': 1.0, 'taproom': 1.0}, 'floor': {}, 'walls': {}, 'sides': {r: {w: [n for n in l if n == '' or n.split('@')[0] in have] for w, l in s.items()} for r, s in furnish_sets.NIGHT.items()}}}
        open(os.path.join(ROOT, 'data/world3d/furnish', t + '.json'), 'w', encoding='utf-8', newline='\n').write(json.dumps(plan, ensure_ascii=False, indent='\t') + '\n')
    p = os.path.join(ROOT, 'data/world3d/kit.json')
    s = open(p, encoding='utf-8', newline='').read()
    house = json.loads(s)['new']['house']
    row = {**house, **{k: {a: ([m for m in b if m in have] if a == 'mesh' and isinstance(b, list) else b) for a, b in {'scale': 1.0, **v}.items()} for k, v in MODELS.items()}}
    light = lambda m: next((m[:-3 if m.endswith('_lt') else None] + '_min' for _ in [0] if m[:-3 if m.endswith('_lt') else None] + '_min' in have), m)
    row = {k: {**v, 'mesh': [light(m) for m in v['mesh']] if isinstance(v['mesh'], list) else light(v['mesh'])} for k, v in row.items()}
    for k, v in row.items():
        for m in v['mesh'] if isinstance(v['mesh'], list) else [v['mesh']]:
            assert m in have, (k, m)
    line = '\t"_all": ' + json.dumps(row) + ','
    s = re.sub(r'(?m)^\t"_all": .*\r?\n', '', s)
    s = s.replace('"new": {', '"new": {' + ('\r\n' if '\r\n' in s else '\n') + line, 1)
    json.loads(s)
    open(p, 'w', encoding='utf-8', newline='').write(s)
    print('WROTE', len(ask), 'plans')


main()

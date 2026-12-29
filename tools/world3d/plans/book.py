"""The drawings (see draw.py). One entry for each kind of building."""


def P(size, door, back, *floors, **k):
    return {'size': size, 'door': door, 'back': back, 'floors': list(floors), **k}


def F(names, rooms, doors, things, **k):
    return {'names': names, 'rooms': [r for r in rooms.splitlines() if r], 'doors': [d.strip() for d in doors.split(',') if d.strip()], 'things': [t.strip() for l in things.strip().splitlines() for t in l.split('#')[0].split(',') if t.strip()], **k}


BOOK = {}

BOOK['bowyer_drawn'] = P((11, 9), 4, 5, F({'s': 'shop_floor', 'w': 'workshop', 'b': 'bedroom'}, '''
sssssswww
sssssswww
sssssswww
sssssssss
sssssbbbb
sssssbbbb
sssssbbbb''', '6 2 E, 5 7 E', '''
bow_wall 1 0, rope_shelf 2 0 1x1, bow_wall 3 0, counter 1 2 S 3x1, counter_turn 4 2 S, counter_gate 4 1 S
fletching_bench 7 0, tool_rack 9 0, log_pile 9 2 W
display_bows 0 4, target 0 7, display_bows 2 5 S
bed 6 5 S, nightstand 7 5 S, wardrobe 8 5 S, chest 9 5 S, reading_chair 9 7 W
'''), types=['bowyer'])

BOOK['tailor_drawn'] = P((11, 9), 4, 5, F({'s': 'shop_floor', 'b': 'bedroom'}, '''
sssssssss
sssssssss
sssssssss
sssssbbbb
sssssbbbb
sssssbbbb
sssssbbbb''', '5 6 E', '''
mirror 1 0, folding_screen 2 0, dress_form 3 0, cloth_shelf 4 0
loom 7 0, spinning_wheel 9 0, counter 7 2 S 3x1, counter_turn 6 2 S flip=true, counter_gate 6 1 S flip=true
display_clothes 0 3, couch 0 6, cloth_table 2 5 S, dress_form 1 7 S
bed 7 4 S, nightstand 6 4 S, wardrobe 8 4 S, washstand 9 4 S, chest_low 9 7 W
'''), types=['tailor'])

BOOK['alchemist_drawn'] = P((11, 9), 4, 5, F({'s': 'shop_floor', 'l': 'laboratory'}, '''
sssssssss
sssssssss
sssssssss
sssssllll
sssssllll
sssssllll
sssssllll''', '5 6 E', '''
jar_shelf 1 0 2x1, seed_drawers 3 0, counter 1 2 S 3x1, counter_turn 4 2 S, counter_gate 4 1 S
globe 6 0, bookshelf 7 0, bookshelf 8 0, desk 9 0, reading_chair 9 2 W
herb_table 0 4, couch 0 6, potted_tree 1 7
cauldron 6 4 S, alchemist_table 7 4 S, jar_shelf 9 4 S 1x1, tub 9 6 W
'''), types=['alchemist'])

BOOK['carpenter_drawn'] = P((13, 10), 5, 6, F({'w': 'workshop', 'b': 'bedroom'}, '''
wwwwwwwwwww
wwwwwwwwwww
wwwwwwwwwww
wwwwwwwwwww
wwwwwwwbbbb
wwwwwwwbbbb
wwwwwwwbbbb
wwwwwwwbbbb''', '7 7 E', '''
timber_stack 1 0, tool_rack 3 0, workbench 4 0
tool_shelf 9 0, log_pile 10 0, counter 9 2 S 3x1, counter_turn 8 2 S flip=true, counter_gate 8 1 S flip=true
workbench 0 2, grindstone 0 4, timber_stack 0 6, display_wood 2 6 S, crate_stack 1 8
bed 9 5 S, chest 8 5 S, nightstand 10 5 S, wardrobe 11 5 S, reading_chair 11 8 W
'''), types=['carpenter'])

BOOK['provisioner_drawn'] = P((11, 9), 4, 5, F({'s': 'shop_floor', 'g': 'storeroom', 'b': 'bedroom'}, '''
sssssgggg
sssssgggg
sssssgggg
sssssssss
sssssbbbb
sssssbbbb
sssssbbbb''', '5 2 E, 5 6 E', '''
jar_shelf 1 0 2x1, hutch 3 0, counter 1 2 S 3x1, counter_turn 4 2 S, counter_gate 4 1 S
sack_pile 6 0, cask_rack 7 0, crate_stack 8 0, shelf 9 0 1x1, grain_barrel 9 3 W
goods_table 0 4 2x1, grain_sacks 0 6, baskets 1 7
wardrobe 6 5 S, bed 7 5 S, nightstand 8 5 S, chest 9 5 S, desk 9 7 W
'''), types=['provisioner'])

BOOK['fishmonger_drawn'] = P((11, 9), 4, 3, F({'s': 'fish_stall', 'b': 'bedroom'}, '''
sssssssss
sssssssss
sssssssss
ssssssbbb
ssssssbbb
ssssssbbb
ssssssbbb''', '6 6 E', '''
fish_table 1 0, tub 4 0
hutch 7 0, cask_rack 8 0, rope_shelf 9 0 1x1, counter 7 2 S 3x1, counter_turn 6 2 S flip=true, counter_gate 6 1 S flip=true
stove 0 2, fish_table 0 4, net_heap 0 6, grain_barrel 1 7
bed 7 4 S, nightstand 8 4 S, wardrobe 9 4 S, chest 9 7 W
'''), types=['fishmonger'])

BOOK['shipwright_drawn'] = P((15, 12), 4, 9, F({'y': 'slipway', 'o': 'office', 'b': 'bedroom'}, '''
yyyyyyyyyoooo
yyyyyyyyyoooo
yyyyyyyyyoooo
yyyyyyyyyyyyy
yyyyyyyyyyyyy
yyyyyyyyyyyyy
yyyyyyyyybbbb
yyyyyyyyybbbb
yyyyyyyyybbbb
yyyyyyyyybbbb''', '9 2 E, 9 9 E', '''
timber_stack 1 0, tool_rack 3 0, workbench 4 0, rope_shelf 6 0, hull 0 2 E
desk 11 0, bookshelf 12 0, map_table 11 2 S, chest 13 0
grindstone 0 7, crate_stack 0 8, net_heap 0 9, rope_coil 1 10, log_pile 13 5 W
wardrobe 10 7 S, bed 11 7 S, nightstand 12 7 S, chest_low 13 7 S, reading_chair 13 10 W
'''), types=['shipwright'], floor='earth')

BOOK['scribe_drawn'] = P((10, 9), 3, 6, F({'s': 'scriptorium', 'b': 'bedroom'}, '''
ssssssss
ssssssss
ssssssss
sssssbbb
sssssbbb
sssssbbb
sssssbbb''', '5 6 E', '''
bookshelf 1 0, scribe_table 2 0, bookshelf 4 0, globe 5 0, sideboard 7 0
lectern 0 2, bookshelf 0 3, couch 0 5, study_table 2 4 S, chair 2 5 N, chair 3 3 S, floor_light 1 7
bed 7 4 S, nightstand 6 4 S, wardrobe 8 4 S, chest 8 7 W
'''), types=['scribe'])

BOOK['bank_drawn'] = P((13, 11), 4, 6, F({'t': 'counting_room', 'o': 'office', 'v': 'vault'}, '''
ttttttttooo
ttttttttooo
ttttttttooo
ttttttttttt
tttttttvvvv
tttttttvvvv
tttttttvvvv
tttttttvvvv
tttttttvvvv''', '8 2 E, 10 4 S', '''
bookshelf 1 0, desk 3 0, globe 5 0, sideboard 7 0 1x1
desk 9 0, bookshelf 10 0, strongbox 11 0, reading_chair 11 3 W
bar_gate 1 4 S, counter 2 4 S 6x1
strongbox 8 5 S, open_chest 9 5 S, strongbox 11 5 S, open_chest 8 7 E, chest 8 8 E, chest_low 11 8 W, low_crates 11 9 W
couch 0 6, potted_tree 1 9, reading_chair 7 6 W, table 7 7 S 1x1, reading_chair 7 8 W, floor_light 0 8
'''), types=['bank'], floor='tiles')

BOOK['jail_drawn'] = P((12, 11), 3, 5, F({'g': 'guard_room', 'x': 'dungeon_cells', 'y': 'dungeon_cells', 'z': 'dungeon_cells'}, '''
ggggggxxxx
ggggggxxxx
ggggggxxxx
ggggggyyyy
ggggggyyyy
ggggggyyyy
ggggggzzzz
ggggggzzzz
ggggggzzzz''', '6 2 E, 6 5 E, 6 8 E', '''
suit_steel 1 0, shield_wall 2 0, desk 3 0, bookshelf 4 0, weapon_rack 5 0, chest 6 0
hearth 0 4, stocks 0 7, study_table 2 5 S, chair 2 6 N, chair 3 4 S, hanging_cage 1 9 S
chains 8 0, straw_heap 10 1 S, bucket 7 1
straw_heap 9 4 S, bucket 10 6
straw_bed 7 7 S 1x1, tub 10 7, straw_heap 9 9 E
'''), types=['jail'], floor='flagstone', style='castlestone')

BOOK['barracks_drawn'] = P((14, 11), 4, 5, F({'t': 'guard_room', 'd': 'barracks_room', 'e': 'barracks_room'}, '''
tttttttddddd
tttttttddddd
tttttttddddd
tttttttddddd
tttttttddddd
ttttttteeeee
ttttttteeeee
ttttttteeeee
ttttttteeeee''', '7 4 E, 7 9 E', '''
axe_wall 3 0, shield_wall 5 0, weapon_rack 6 0, suit_plate 7 0
training_dummy 0 4, weapon_wall 0 5 2x1, hearth 0 7, training_dummy 1 9 N
study_table 2 7 S, dining_bench 2 8 N, dining_bench 2 6 S, stand_flag 7 6 W
row_bunk 8 0 S, chest 9 0, row_bunk 10 0 S, nightstand 11 0, row_bunk 12 0 S, low_crates 12 4 W
row_bunk 9 6 S, nightstand 10 6 S, row_bunk 11 6 S, chest 12 6 S, desk 12 9 W
'''), F({'o': 'barracks_room', 'c': 'office', 'd': 'barracks_room'}, '''
oooooooccccc
oooooooccccc
oooooooccccc
oooooooccccc
oooooooccccc
oooooooddddd
oooooooddddd
oooooooddddd
oooooooddddd''', '7 4 E, 7 7 E', '''
row_bunk 3 0 S, chest 4 0, row_bunk 5 0 S, nightstand 6 0, row_bunk 7 0 S
axe_wall 0 4 2x1, row_bunk 0 6 E, nightstand 0 7, row_bunk 0 8 E, study_table 3 6 S, dining_bench 3 7 N, dining_bench 3 5 S
desk 9 0, bookshelf 10 0, map_table 11 0, chest 12 3 W, reading_chair 9 2 N
row_bunk 9 6 S, nightstand 10 6 S, row_bunk 11 6 S, chest 12 6 S, stand_flag 8 6 S
'''), types=['barracks'], floor='flagstone', style='castlestone')

BOOK['hospital_drawn'] = P((14, 11), 5, 8, F({'w': 'sick_ward', 'a': 'apothecary', 'o': 'office', 'b': 'bedroom'}, '''
wwwwwwwwaaaa
wwwwwwwwaaaa
wwwwwwwwaaaa
wwwwwwwwoooo
wwwwwwwwoooo
wwwwwwwwoooo
wwwwwwwwbbbb
wwwwwwwwbbbb
wwwwwwwwbbbb''', '8 2 E, 8 5 E, 8 8 E', '''
ward_bed 3 0 S, folding_screen 4 0, ward_bed 5 0 S, nightstand 6 0, ward_bed 7 0 S
ward_bed 0 4 E, nightstand 0 5, ward_bed 0 6 E, hearth 0 7, potted_tree 1 9, arena_bench 8 6 W 1x1
jar_shelf 9 0 2x1, cauldron 11 0, seed_drawers 12 0, herb_table 12 2 W
desk 10 4 S, bookshelf 11 4 S, globe 12 4 S, reading_chair 12 6 W
wardrobe 10 7 S, bed 11 7 S, chest 12 7 S
'''), F({'w': 'sick_ward', 'a': 'sick_ward', 'b': 'bedroom'}, '''
wwwwwwwwaaaa
wwwwwwwwaaaa
wwwwwwwwaaaa
wwwwwwwwaaaa
wwwwwwwwaaaa
wwwwwwwwbbbb
wwwwwwwwbbbb
wwwwwwwwbbbb
wwwwwwwwbbbb''', '8 4 E, 8 8 E', '''
ward_bed 3 0 S, nightstand 4 0, ward_bed 5 0 S, folding_screen 6 0, ward_bed 7 0 S
ward_bed 0 4 E, nightstand 0 5, ward_bed 0 6 E, hearth 0 7, potted_tree 1 9
ward_bed 10 0 S, nightstand 11 0, ward_bed 12 0 S, washstand 12 4 W
wardrobe 9 6 S, bed 10 6 S, nightstand 11 6 S, bed 12 6 S, desk 12 9 W
'''), types=['hospital'])

BOOK['brothel_drawn'] = P((13, 11), 4, 6, F({'p': 'parlour', 'a': 'boudoir', 'b': 'boudoir', 'c': 'boudoir'}, '''
pppppppaaaa
pppppppaaaa
pppppppaaaa
pppppppbbbb
pppppppbbbb
pppppppbbbb
pppppppcccc
pppppppcccc
pppppppcccc''', '7 2 E, 7 5 E, 7 8 E', '''
wine_rack 1 0, cask_rack 2 0, hutch 3 0, keg_stack 4 0, bar_counter 1 2 S 4x1, counter_turn 5 2 S, counter_gate 5 1 S, stool 2 3 N, stool 3 3 N
stage 0 5 E, round_table 4 6 S, taproom_chair 5 6 W, taproom_chair 4 7 N, taproom_chair 4 5 S
couch 7 4 W, couch 7 7 W, floor_light 7 6 W, potted_tree 1 9
mirror 8 0, bed 9 0 S, folding_screen 10 0, washstand 11 0
bed 10 4 S 2x2, nightstand 9 4 S, chest_low 11 6 W
wardrobe 8 7 S, bed 9 7 S, mirror 10 7 S, reading_chair 11 9 W
'''), types=['brothel'])

BOOK['warehouse_drawn'] = P((13, 11), 5, 5, F({'w': 'warehouse_floor', 'o': 'office'}, '''
wwwwwwwwwww
wwwwwwwwwww
wwwwwwwwwww
wwwwwwwwwww
wwwwwwwwwww
wwwwwwwwwww
wwwwwwwwooo
wwwwwwwwooo
wwwwwwwwooo''', '8 8 E', '''
crate_stack 1 0, cask_rack 2 0, barrel_stack 3 0, shelf 6 0, sack_pile 8 0, timber_stack 9 0, keg_stack 11 0
grain_sacks 0 2, cloth_bolts 0 3, cask_rack 0 5, crate_stack 0 7, rope_coil 1 9
isle_crates 9 3 S, isle_barrels 10 3 S, isle_sacks 9 4 S, low_crates 10 4 S, barrow 3 5 S
desk 10 7 S, bookshelf 11 7 S, strongbox 9 7 S
'''), types=['warehouse'], floor='flagstone')

BOOK['warriors_guild_drawn'] = P((16, 13), 7, 8, F({'t': 'training_hall', 'r': 'ring', 'a': 'armoury_hall', 'o': 'office', 'b': 'bunk_room'}, '''
tttttttttaaaaa
tttttttttaaaaa
tttttttttaaaaa
ttrrrrtttaaaaa
ttrrrrtttooooo
ttrrrrtttooooo
ttrrrrtttooooo
tttttttttbbbbb
tttttttttbbbbb
tttttttttbbbbb
tttttttttbbbbb''', '6 5 E, 9 3 E, 9 6 E, 9 10 E', '''
shield_wall 1 0, axe_wall 2 0, suit_plate 4 0, weapon_rack 5 0, suit_steel 6 0, stand_flag 9 0
training_dummy 0 2, arena_bench 0 4, arena_bench 0 6, hearth 0 9
training_dummy 9 4 W, training_dummy 9 8 W, long_board 3 10 S, dining_bench 3 9 S, dining_bench 4 11 N
suit_leather 10 0, weapon_wall 11 0 2x1, bow_wall 13 0, suit_plate 14 0, display_swords 12 3 S
desk 11 5 S, bookshelf 12 5 S, strongbox 13 5 S, globe 14 5 S, reading_chair 14 7 W
row_bunk 10 8 S, chest 11 8 S, row_bunk 12 8 S, nightstand 13 8 S, row_bunk 14 8 S
'''), types=['warriors_guild'])

BOOK['mages_guild_drawn'] = P((16, 13), 5, 8, F({'l': 'library', 'a': 'laboratory', 's': 'scriptorium', 'b': 'bedroom'}, '''
lllllllllaaaaa
lllllllllaaaaa
lllllllllaaaaa
lllllllllaaaaa
lllllllllsssss
lllllllllsssss
lllllllllsssss
lllllllllbbbbb
lllllllllbbbbb
lllllllllbbbbb
lllllllllbbbbb''', '9 3 E, 9 6 E, 9 10 E', '''
bookshelf 3 0, bookshelf 4 0, sideboard 5 0, mirror 7 0, bookshelf 8 0, stand_flag 9 0
enchanter_table 0 3, bookshelf 0 5, bookshelf 0 6, hearth 0 8, reading_chair 2 7 S, reading_chair 2 10 N
lectern 5 3 S, reading_table 5 6 S, chair 5 7 N, chair 6 5 S, floor_light 9 8 W
alchemist_table 10 0, cauldron 12 0, jar_shelf 13 0 2x1, herb_table 14 3 W
scribe_table 11 5 S, bookshelf 13 5 S, desk 14 5 S
bed 11 8 S 2x2, nightstand 13 8 S, wardrobe 14 8 S, chest 10 8 S, washstand 14 11 W
'''), F({'l': 'laboratory', 'a': 'bedroom', 's': 'library', 'b': 'bedroom'}, '''
lllllllllaaaaa
lllllllllaaaaa
lllllllllaaaaa
lllllllllaaaaa
lllllllllsssss
lllllllllsssss
lllllllllsssss
lllllllllbbbbb
lllllllllbbbbb
lllllllllbbbbb
lllllllllbbbbb''', '9 3 E, 9 6 E, 9 10 E', '''
jar_shelf 3 0 2x1, seed_drawers 5 0, cauldron 6 0, alchemist_table 7 0, bookshelf 9 0
enchanter_table 0 4, globe 0 6, mirror 0 7, hearth 0 9, reading_chair 2 8 S, herb_table 4 6 S, lectern 6 9 S, floor_light 9 8 W
bed 11 0 S, nightstand 12 0, bed 13 0 S, wardrobe 14 0, chest 14 3 W
bookshelf 11 5 S, bookshelf 12 5 S, desk 13 5 S, bookshelf 14 5 S
bed 11 8 S, nightstand 12 8 S, bed 13 8 S, wardrobe 14 8 S, washstand 14 11 W
'''), types=['mages_guild'])

BOOK['rangers_guild_drawn'] = P((17, 13), 5, 9, F({'r': 'archery_range', 'w': 'workshop', 'o': 'office', 'b': 'bunk_room'}, '''
rrrrrrrrrrwwwww
rrrrrrrrrrwwwww
rrrrrrrrrrwwwww
rrrrrrrrrrwwwww
rrrrrrrrrrooooo
rrrrrrrrrrooooo
rrrrrrrrrrooooo
rrrrrrrrrrbbbbb
rrrrrrrrrrbbbbb
rrrrrrrrrrbbbbb
rrrrrrrrrrbbbbb''', '10 3 E, 10 6 E, 10 10 E', '''
target 1 0, target 3 0, bow_wall 5 0, suit_leather 6 0, display_bows 7 0, stand_flag 10 0
weapon_rack 0 6, hearth 0 9, long_board 6 9 S, dining_bench 6 8 S, dining_bench 7 10 N, display_bows 6 4 S, potted_tree 10 8 W
fletching_bench 11 0, rope_shelf 13 0 1x1, tool_rack 14 0, log_pile 15 2 W
map_table 12 5 S, bookshelf 14 5 S, desk 15 5 S
row_bunk 11 8 S, chest 12 8 S, row_bunk 13 8 S, nightstand 14 8 S, row_bunk 15 8 S
'''), types=['rangers_guild'])

BOOK['temple_drawn'] = P((14, 18), 6, 2, F({'n': 'nave', 'l': 'library', 's': 'sacristy', 'b': 'bedroom'}, '''
nnnnnnnnnnnn
nnnnnnnnnnnn
nnnnnnnnnnnn
nnnnnnnnnnnn
nnnnnnnnnnnn
nnnnnnnnnnnn
nnnnnnnnnnnn
nnnnnnnnnnnn
nnnnnnnnnnnn
nnnnnnnnnnnn
llllnnnnssss
llllnnnnssss
llllnnnnssss
llllnnnnbbbb
llllnnnnbbbb
llllnnnnbbbb''', '4 13 E, 8 12 E, 8 15 E', '''
bookshelf 1 0, candle_stand 2 0, altar 6 1 S, candle_stand 5 1 S, candle_stand 8 1 S, stand_flag 4 0, stand_flag 9 0, lectern 4 3 S
pew_row 2 5 N, pew_row 4 5 N, pew_row 8 5 N, pew_row 10 5 N, pew_row 2 6 N, pew_row 4 6 N, pew_row 8 6 N, pew_row 10 6 N, pew_row 2 7 N, pew_row 4 7 N, pew_row 8 7 N, pew_row 10 7 N, pew_row 2 8 N, pew_row 4 8 N, pew_row 8 8 N, pew_row 10 8 N, pew_row 2 9 N, pew_row 4 9 N, pew_row 8 9 N, pew_row 10 9 N, sideboard 0 5, candle_stand 0 8, potted_tree 12 1 S
bookshelf 1 11 S, bookshelf 2 11 S, study_table 2 14 S, chair 2 15 N, desk 3 11 S
wardrobe 10 11 S, sideboard 11 11 S, chest 12 13 W
bed 10 14 S, nightstand 11 14 S, chest 12 14 S
'''), types=['temple'], floor='flagstone', style='sandstone')

BOOK['stables_drawn'] = P((14, 11), 5, 9, F({'s': 'stalls', 't': 'tack_room', 'o': 'office'}, '''
sssssssssttt
sssssssssttt
sssssssssttt
sssssssssttt
ssssssssssss
sssssssssooo
sssssssssooo
sssssssssooo
sssssssssooo''', '9 3 E, 9 8 E', '''
horse_stall 1 0, horse_stall 3 0, horse_stall 5 0, horse_stall 7 0
horse_stall 0 4 E, horse_stall 0 6 E, hay_bales 0 8, feed_trough 7 6 S, barrow 7 8 S, hay_heap 2 8 S, tub 0 3
saddle_rack 10 0, tool_rack 11 0, saddle_rack 12 0, chest 12 3 W
desk 10 6 S, row_bunk 12 6 S, chest_low 11 6 S
'''), types=['stables'], floor='earth', barn_door=True, style='log')

BOOK['barn_drawn'] = P((12, 10), 5, 9, F({'t': 'threshing_floor'}, '''
tttttttttt
tttttttttt
tttttttttt
tttttttttt
tttttttttt
tttttttttt
tttttttttt
tttttttttt''', '', '''
horse_stall 1 0, horse_stall 3 0, horse_stall 5 0, workbench 7 0, tool_rack 10 0
hay_bales 0 3, saddle_rack 0 5, grain_sacks 0 6, log_pile 0 7, crate_stack 1 8 S
feed_trough 10 3 W, hay_low 10 5 W, barrow 8 7 S
'''), types=['barn'], floor='earth', barn_door=True, style='log')

BOOK['farmhouse_drawn'] = P((12, 9), 3, 5, F({'l': 'living_room', 'a': 'bedroom', 'b': 'bedroom'}, '''
llllllaaaa
llllllaaaa
llllllaaaa
llllllbbbb
llllllbbbb
llllllbbbb
llllllbbbb''', '6 2 E, 6 6 E', '''
hutch 3 0, jar_shelf 4 0 1x1, sideboard 5 0 1x1, grain_sacks 6 0
hearth 0 3, own_wheel 0 6, chest 0 5, long_board 3 4 S, dining_bench 3 5 N, dining_bench 4 3 S, baskets 1 7
bed 8 0 S, nightstand 9 0, wardrobe 10 0, chest_low 7 0
wardrobe 7 4 S, bed 8 4 S 2x2, washstand 10 4 S, chest 10 7 W
'''), F({'l': 'bedroom', 'a': 'bedroom'}, '''
llllllaaaa
llllllaaaa
llllllaaaa
llllllaaaa
llllllaaaa
llllllaaaa
llllllaaaa''', '6 5 E', '''
bed 3 0 S, nightstand 4 0, bed 5 0 S, wardrobe 6 0
chest 0 4, own_wheel 0 6, reading_chair 3 5 N, baskets 1 7
bed 8 0 S, nightstand 9 0, wardrobe 10 0, washstand 7 0, chest_low 10 5 W, grain_sacks 10 7 W
'''), types=['farmhouse'])

BOOK['villa_drawn'] = P((13, 11), 4, 6, F({'l': 'living_room', 'k': 'kitchen', 's': 'library', 'b': 'bedroom'}, '''
lllllllkkkk
lllllllkkkk
lllllllkkkk
lllllllssss
lllllllssss
lllllllssss
lllllllbbbb
lllllllbbbb
lllllllbbbb''', '7 2 E, 7 5 E, 7 8 E', '''
sideboard 3 0, armour_figure 5 0, couch 6 0
hearth 0 4, reading_chair 2 3 S, reading_chair 2 6 N, wine_rack 0 7, long_board 4 5 S, chair 4 4 S, chair 6 4 S, chair 4 6 N, chair 6 6 N, floor_light 1 9
stove 8 0, hutch 9 0, jar_shelf 10 0 1x1, cask_rack 11 0, kitchen_isle 10 2 S
bookshelf 8 4 S, bookshelf 9 4 S, desk 10 4 S, bookshelf 11 4 S, reading_chair 11 6 W
mirror 8 7 S, bed 9 7 S 2x2, wardrobe 11 7 S, chest_low 11 9 W
'''), F({'l': 'lounge', 'a': 'bedroom', 'b': 'bedroom'}, '''
lllllllaaaa
lllllllaaaa
lllllllaaaa
lllllllaaaa
lllllllaaaa
lllllllbbbb
lllllllbbbb
lllllllbbbb
lllllllbbbb''', '7 4 E, 7 8 E', '''
bookshelf 3 0, couch 4 0, sideboard 5 0, globe 7 0
desk 0 4, bookshelf 0 6, potted_tree 1 9, gaming_table 4 6 S, chair 5 6 W, chair 4 5 S, own_wheel 0 8
wardrobe 8 0, bed 9 0 S 2x2, mirror 11 0, chest_low 11 3 W
wardrobe 8 6 S, bed 9 6 S, nightstand 10 6 S, bed 11 6 S, washstand 11 9 W
'''), types=['villa'])

BOOK['manor_drawn'] = P((17, 14), 6, 8, F({'l': 'living_room', 'k': 'kitchen', 's': 'library', 'b': 'bedroom', 'g': 'bedroom'}, '''
llllllllllkkkkk
llllllllllkkkkk
llllllllllkkkkk
llllllllllsssss
llllllllllsssss
llllllllllsssss
llllllllllbbbbb
llllllllllbbbbb
llllllllllbbbbb
llllllllllggggg
llllllllllggggg
llllllllllggggg''', '10 2 E, 10 5 E, 10 8 E, 10 11 E', '''
suit_plate 3 0, sideboard 4 0, stand_flag 6 0, couch 7 0, suit_steel 10 0
hearth 0 5, reading_chair 2 4 S, reading_chair 2 7 N, wine_rack 0 8, gaming_table 2 10 S, chair 3 10 W, chair 2 9 S, potted_tree 1 12
long_board 5 5 S, long_board 5 7 S, dining_bench 5 4 S, dining_bench 6 8 N, floor_light 10 6 W, sideboard 10 9 W 1x1
stove 11 0, hutch 12 0, jar_shelf 13 0 1x1, cask_rack 14 0, grain_sacks 15 0, kitchen_isle 13 2 S
bookshelf 11 4 S, bookshelf 12 4 S, globe 13 4 S, desk 14 4 S, bookshelf 15 4 S, reading_chair 15 6 W
nightstand 11 7 S, bed 12 7 S 2x2, mirror 14 7 S, wardrobe 15 7 S, chest_low 15 9 W
bed 12 10 S, nightstand 13 10 S, washstand 14 10 S, chest 15 10 S
'''), F({'l': 'lounge', 'a': 'bedroom', 'b': 'bedroom', 'c': 'bedroom'}, '''
llllllllllaaaaa
llllllllllaaaaa
llllllllllaaaaa
llllllllllaaaaa
llllllllllbbbbb
llllllllllbbbbb
llllllllllbbbbb
llllllllllbbbbb
llllllllllccccc
llllllllllccccc
llllllllllccccc
llllllllllccccc''', '10 3 E, 10 7 E, 10 11 E', '''
bookshelf 3 0, sideboard 4 0, couch 6 0, globe 8 0, stand_flag 10 0
hearth 0 5, reading_chair 2 4 S, reading_chair 2 7 N, bookshelf 0 8, potted_tree 1 12, gaming_table 5 6 S, chair 6 6 W, chair 5 5 S, own_wheel 0 10, map_table 6 10 S
wardrobe 11 0, bed 12 0 S 2x2, nightstand 14 0, mirror 15 0, chest_low 15 3 W
wardrobe 12 5 S, bed 13 5 S, nightstand 14 5 S, washstand 15 5 S, reading_chair 15 7 W
bed 12 9 S, nightstand 13 9 S, bed 14 9 S, wardrobe 15 9 S, chest 15 11 W
'''), types=['manor'])

BOOK['shack_drawn'] = P((7, 7), 3, 2, F({'l': 'living_room'}, '''
lllll
lllll
lllll
lllll
lllll''', '', '''
stove 1 0, shelf 3 0 1x1, straw_bed 5 0 S, table 0 3 1x1, chair 1 3 W, stool 0 4, chest 5 4 W, grain_sacks 1 5
'''), types=['shack'])

BOOK['castle_drawn'] = P((26, 20), 12, 16, F({'h': 'great_hall', 'k': 'kitchen', 's': 'storeroom', 'g': 'gatehouse', 't': 'treasury', 'a': 'armoury_hall', 'r': 'royal_chambers', 'b': 'barracks_room'}, '''
kkkkkkkhhhhhhhhhrrrrrrrr
kkkkkkkhhhhhhhhhrrrrrrrr
kkkkkkkhhhhhhhhhrrrrrrrr
kkkkkkkhhhhhhhhhrrrrrrrr
kkkkkkkhhhhhhhhhrrrrrrrr
kkkkkkkhhhhhhhhhtttttttt
ssssssshhhhhhhhhtttttttt
ssssssshhhhhhhhhtttttttt
ssssssshhhhhhhhhtttttttt
ssssssshhhhhhhhhaaaaaaaa
ssssssshhhhhhhhhaaaaaaaa
ssssssshhhhhhhhhaaaaaaaa
ssssssshhhhhhhhhaaaaaaaa
ggggggghhhhhhhhhbbbbbbbb
ggggggghhhhhhhhhbbbbbbbb
ggggggghhhhhhhhhbbbbbbbb
ggggggghhhhhhhhhbbbbbbbb
ggggggghhhhhhhhhbbbbbbbb''', '7 4 E, 7 9 E, 7 15 E, 16 4 E, 16 8 E, 16 12 E, 16 16 E', '''
throne 12 1 S, stand_flag 11 0, stand_flag 13 0, suit_plate 9 0, suit_plate 15 0, column 9 4, column 15 5, column 9 10, column 15 10, column 9 16, column 15 14
long_board 10 6 E, long_board 14 6 E, arena_bench 8 6 E, arena_bench 16 9 W 2x1
carpet 12 3 E 2x1, carpet 12 5 E, carpet 12 7 E, carpet 12 9 E, carpet 12 11 E, carpet 12 13 E
stove 3 0, hutch 4 0, jar_shelf 5 0 1x1, cask_rack 6 0, grain_sacks 7 0, kitchen_isle 3 3 S, tub 0 4
crate_stack 1 7 S, barrel_stack 2 7 S, keg_stack 3 7 S, shelf 4 7 S, sack_pile 0 9, wine_rack 0 10, cask_rack 0 11
weapon_rack 1 14 S, shield_wall 2 14 S, axe_wall 3 14 S, hearth 0 16, study_table 3 16 S, chair 3 17 N, chair 4 15 S
sideboard 17 0, bed 19 0 S 2x2, nightstand 21 0, wardrobe 22 0, mirror 23 0, bookshelf 24 0, couch 24 3 W, reading_table 20 4 S
strongbox 17 6 S, open_chest 18 6 S, strongbox 20 6 S, jewel_case 21 6 S, open_chest 24 6 S, strongbox 24 8 W
suit_steel 18 10 S, weapon_wall 19 10 S 2x1, suit_leather 21 10 S, bow_wall 22 10 S, suit_plate 23 10 S, display_swords 20 12 S
row_bunk 17 14 S, chest 18 14 S, row_bunk 19 14 S, nightstand 20 14 S, row_bunk 21 14 S, chest 22 14 S, row_bunk 23 14 S, study_table 20 17 S, dining_bench 20 18 N
'''), F({'h': 'library', 'b': 'royal_chambers', 'c': 'bedroom', 'd': 'bedroom', 'e': 'armoury_hall', 'f': 'lounge', 'g': 'bedroom'}, '''
hhhhhhhfffffffffbbbbbbbb
hhhhhhhfffffffffbbbbbbbb
hhhhhhhfffffffffbbbbbbbb
hhhhhhhfffffffffbbbbbbbb
hhhhhhhfffffffffbbbbbbbb
hhhhhhhfffffffffcccccccc
hhhhhhhfffffffffcccccccc
hhhhhhhfffffffffcccccccc
hhhhhhhfffffffffcccccccc
gggggggfffffffffdddddddd
gggggggfffffffffdddddddd
gggggggfffffffffdddddddd
gggggggfffffffffdddddddd
gggggggfffffffffeeeeeeee
gggggggfffffffffeeeeeeee
gggggggfffffffffeeeeeeee
gggggggfffffffffeeeeeeee
gggggggfffffffffeeeeeeee''', '7 4 E, 16 4 E, 16 7 E, 16 11 E, 16 15 E, 7 11 E', '''
bookshelf 3 0, bookshelf 4 0, globe 5 0, bookshelf 6 0, bookshelf 7 0, hearth 0 4, reading_chair 2 5 N, lectern 5 4 S, desk 0 7, study_table 3 7 S, chair 3 8 N
stand_flag 9 0, couch 10 0, sideboard 12 0, couch 14 0, stand_flag 16 0, carpet 12 5 E, carpet 12 8 E, carpet 12 11 E, gaming_table 11 13 S, chair 12 13 W, chair 11 12 S, long_board 11 16 S, dining_bench 11 17 N, suit_plate 8 1 E, suit_steel 8 14 E, potted_tree 8 17 E, potted_tree 16 17 W
sideboard 17 0, bed 19 0 S 2x2, nightstand 21 0, wardrobe 22 0, mirror 23 0, washstand 24 0, chest 24 4 W, reading_chair 21 4 N
wardrobe 18 6 S, bed 19 6 S 2x2, nightstand 21 6 S, folding_screen 22 6 S, chest 23 6 S, reading_chair 24 8 W
bed 19 10 S, nightstand 20 10 S, bed 21 10 S, wardrobe 22 10 S, chest 23 10 S
suit_steel 18 14 S, weapon_wall 19 14 S 2x1, suit_leather 21 14 S, bow_wall 22 14 S, suit_plate 23 14 S, display_swords 20 17 S
bed 2 10 S, nightstand 3 10 S, bed 4 10 S, wardrobe 5 10 S, washstand 6 10 S, chest 0 12, couch 0 14, own_wheel 0 16, chest_low 1 18 N
'''), types=['castle'], floor='flagstone')

BOOK['fighting_pit_drawn'] = P((15, 14), 7, 7, F({'a': 'arena', 'r': 'ring'}, '''
aaaaaaaaaaaaa
aaaaaaaaaaaaa
aaaaaaaaaaaaa
aaarrrrrrraaa
aaarrrrrrraaa
aaarrrrrrraaa
aaarrrrrrraaa
aaarrrrrrraaa
aaarrrrrrraaa
aaaaaaaaaaaaa
aaaaaaaaaaaaa
aaaaaaaaaaaaa''', '6 9 S', '''
stand_flag 1 0, arena_bench 4 0, arena_bench 9 0, stand_flag 12 0, weapon_rack 13 1 W
arena_bench 0 3, arena_bench 0 6, weapon_rack 0 9, barrel_stack 0 11
arena_bench 13 4 W, arena_bench 13 8 W, keg_stack 13 11 W, low_crates 12 12 N
brazier 2 2, brazier 12 2, brazier 2 11, brazier 12 11, training_dummy 13 6 W, grain_barrel 1 12 N, sack_pile 2 12 N
'''), types=['fighting_pit'], floor='earth', open_air=True)

# More shapes for taverns (the owner, 29 December 2026: "I don't want every single tavern in the game to be only those 2 exact shapes"). Drawings to choose from;
# the chosen ones are built as finished sets like tavern_hearth and tavern_garden. "waits": they stand in no town.
def tavern(size, door, *floors, **k):
    """A drawing with free corners: a blank in the rows is no floor; what is more than one cell from any floor lies outside."""
    w, h = size
    floor = {(x + 1, y + 1) for y, r in enumerate(floors[0]['rooms']) for x, c in enumerate(r) if c != ' '}
    out = {(x, y) for y in range(h) for x in range(w) if not any((x + a, y + b) in floor for a in (-1, 0, 1) for b in (-1, 0, 1))}
    return P(size, door, None, *floors, out=out, types=['tavern'], waits=True, style='timber', **k)


BOOK['tavern_t_drawn'] = tavern((21, 16), 9, F({'t': 'taproom', 'k': 'kitchen', 'a': 'guest_room', 'b': 'guest_room'}, '''
kkkktttttttttaaaaaa
kkkktttttttttaaaaaa
kkkktttttttttaaaaaa
kkkktttttttttbbbbbb
kkkktttttttttbbbbbb
kkkktttttttttbbbbbb
    ttttttttt      
    ttttttttt      
    ttttttttt      
    ttttttttt      
    ttttttttt      
    ttttttttt      
    ttttttttt      
    ttttttttt      ''', '4 1 E, 13 2 E, 13 5 E', '''
stove 1 0, hutch 2 0, jar_shelf 3 0 1x1, kitchen_isle 2 3 S, baskets 0 5, grain_sacks 0 6
cask_rack 5 0, wine_rack 6 0, cask_rack 7 0, jar_shelf 8 0 1x1, sideboard 11 0 1x1, key_board 12 0
bar_counter 5 2 S 4x1, counter_turn 9 2 S, counter_gate 9 1 S, stool 5 3 N, stool 6 3 N, stool 7 3 N, stool 8 3 N
round_table 7 6 S, taproom_chair 6 6 E, taproom_chair 8 6 W, taproom_chair 7 5 S
hearth 4 8 E, reading_chair 6 8 W, reading_chair 5 10 N, hide_rug 5 8 E
long_board 9 8 S, dining_bench 9 7 S, dining_bench 9 9 N
round_table 13 9 S, taproom_chair 12 9 E, taproom_chair 13 8 S, taproom_chair 13 10 N
booth 5 13 S 3x2, booth 11 13 S 3x2, sideboard 4 11 E 1x1, potted_tree 13 11 W
wardrobe 14 0, bed 15 0 S, nightstand 16 0, washstand 17 0, chest 18 0, reading_chair 19 2 W
bed 15 4 S, nightstand 16 4 S, bed 17 4 S, wardrobe 18 4 S, washstand 19 4 S, chest 19 6 W
'''))

BOOK['tavern_court_drawn'] = tavern((21, 15), 3, F({'t': 'taproom', 'k': 'kitchen', 'a': 'guest_room', 'b': 'guest_room'}, '''
ttttttttttkkkkaaaaa
ttttttttttkkkkaaaaa
ttttttttttkkkkaaaaa
ttttttttttttttaaaaa
ttttttttttttttaaaaa
ttttttttttttttaaaaa
ttttttttttttttbbbbb
ttttt         bbbbb
ttttt         bbbbb
ttttt         bbbbb
ttttt         bbbbb
ttttt         bbbbb
ttttt         bbbbb''', '10 1 E, 14 5 E, 14 7 E', '''
stove 11 0, hutch 12 0, jar_shelf 13 0 2x1, kitchen_isle 12 3 S, baskets 11 3 S, key_board 13 4 S, sideboard 14 4 S 1x1
cask_rack 7 0, wine_rack 8 0, cask_rack 9 0, bar_counter 7 2 S 4x1, counter_turn 6 2 S flip=true, counter_gate 6 1 S flip=true
stool 7 3 N, stool 8 3 N, stool 9 3 N, stool 10 3 N, bookshelf 5 0, booth 1 1 S 3x2
hearth 0 5, reading_chair 2 4 S, reading_chair 2 7 N, hide_rug 1 5 E
round_table 6 6 S, taproom_chair 5 6 E, taproom_chair 7 6 W, taproom_chair 6 5 S, long_board 10 6 S, dining_bench 10 5 S, dining_bench 10 7 N
long_board 3 9 S, dining_bench 3 8 S, dining_bench 3 10 N, booth 3 11 S 3x2, sideboard 0 9 E 1x1, potted_tree 5 13 W
wardrobe 15 0, nightstand 16 0, bed 17 0 S 2x2, four_poster 17 0 S, washstand 19 0, chest 19 4 W, hide_rug 17 3 S, reading_chair 19 6 W
bed 16 7 S, nightstand 17 7 S, bed 18 7 S, wardrobe 19 7 S, washstand 14 9 E, chest 19 9 W, tub 19 12 W, round_table 17 11 S, taproom_chair 16 11 E, taproom_chair 18 11 W
'''))

BOOK['tavern_tall_drawn'] = tavern((11, 15), 5, F({'t': 'taproom', 'k': 'kitchen'}, '''
ttttkkkkk
ttttkkkkk
ttttkkkkk
ttttttttt
ttttttttt
ttttttttt
ttttttttt
ttttttttt
ttttttttt
ttttttttt
ttttttttt
ttttttttt
ttttttttt''', '6 3 S', '''
key_board 3 0, sideboard 4 0 1x1, stove 5 0, hutch 6 0, jar_shelf 7 0 2x1, grain_sacks 9 0, kitchen_isle 7 2 S
cask_rack 7 4 S, wine_rack 8 4 S, cask_rack 9 4 S, bar_counter 6 6 S 4x1, counter_turn 5 6 S flip=true, counter_gate 5 5 S flip=true
stool 6 7 N, stool 7 7 N, stool 8 7 N, stool 9 7 N
hearth 0 5, reading_chair 2 4 S, reading_chair 2 7 N, hide_rug 1 5 E, cask_rack 0 9
long_board 2 10 S, dining_bench 2 9 S, dining_bench 2 11 N
round_table 8 10 S, taproom_chair 7 10 E, taproom_chair 9 10 W, taproom_chair 8 9 S, booth 1 12 S 3x2, booth 7 12 S 3x2
'''), F({'h': 'corridor', 'a': 'guest_room', 'b': 'guest_room', 'c': 'guest_room'}, '''
hhaaaaaaa
hhaaaaaaa
hhaaaaaaa
hhaaaaaaa
hhbbbbbbb
hhbbbbbbb
hhbbbbbbb
hhbbbbbbb
hhccccccc
hhccccccc
hhccccccc
hhccccccc
hhccccccc''', '2 3 E, 2 7 E, 2 11 E', '''
sideboard 0 5 E 1x1, bookshelf 0 9 E, potted_tree 1 13
wardrobe 3 0, nightstand 4 0, bed 5 0 S 2x2, four_poster 5 0 S, washstand 8 0, chest 9 0, reading_chair 9 3 W, hide_rug 5 2 S
bed 4 5 S, nightstand 5 5 S, bed 6 5 S, wardrobe 7 5 S, chest 8 5 S, washstand 9 5 S, round_table 7 7 S, taproom_chair 8 7 W
bed 4 9 S, nightstand 5 9 S, wardrobe 6 9 S, chest 7 9 S, washstand 9 9 S, folding_screen 8 11 S, tub 9 12 W, reading_chair 5 12 N
'''))

BOOK['tavern_cross_drawn'] = tavern((17, 15), 8, F({'t': 'taproom', 'k': 'kitchen'}, '''
    ttttttt    
    ttttttt    
    ttttttt    
    ttttttt    
tttttttttttkkkk
tttttttttttkkkk
tttttttttttkkkk
tttttttttttkkkk
tttttttttttkkkk
    ttttttt    
    ttttttt    
    ttttttt    
    ttttttt    ''', '11 6 E', '''
cask_rack 5 0, wine_rack 6 0, cask_rack 7 0, jar_shelf 8 0 1x1, key_board 10 0, sideboard 11 0 1x1
bar_counter 5 2 S 4x1, counter_turn 9 2 S, counter_gate 9 1 S, stool 5 3 N, stool 6 3 N, stool 7 3 N, stool 8 3 N
stove 12 4 S, hutch 13 4 S, jar_shelf 14 4 S 2x1, kitchen_isle 13 7 S, grain_sacks 15 9 W, baskets 15 8 W
hearth 0 7, reading_chair 3 7 W, reading_chair 2 9 N, hide_rug 1 7 E
long_board 7 6 S, dining_bench 7 5 S, dining_bench 7 7 N
round_table 10 9 S, taproom_chair 9 9 E, taproom_chair 11 9 W, taproom_chair 10 8 S
round_table 6 10 S, taproom_chair 5 10 E, taproom_chair 6 9 S, booth 5 12 S 3x2, booth 9 12 S 3x2
'''), F({'h': 'corridor', 'a': 'guest_room', 'b': 'guest_room', 'c': 'guest_room'}, '''
    aaaaaaa    
    aaaaaaa    
    aaaaaaa    
    aaaaaaa    
hhhhaaaaaaabbbb
hhhhhhhhhhhbbbb
hhhhhhhhhhhbbbb
hhhhcccccccbbbb
hhhhcccccccbbbb
    ccccccc    
    ccccccc    
    ccccccc    
    ccccccc    ''', '4 5 E, 11 7 E, 7 7 S', '''
bookshelf 0 8 E, sideboard 8 6 S 1x1, potted_tree 11 6 S, reading_chair 2 9 N
wardrobe 5 0, nightstand 6 0, bed 7 0 S 2x2, four_poster 7 0 S, washstand 10 0, chest 11 0, reading_chair 11 3 W, hide_rug 7 2 S
bed 13 4 S, nightstand 14 4 S, wardrobe 15 4 S, washstand 15 7 W, chest 15 9 W
wardrobe 5 8 S, bed 8 8 S, nightstand 9 8 S, bed 10 8 S, washstand 11 8 S, chest 4 11 E, folding_screen 9 11 S, tub 10 12 S, reading_chair 6 12 N
'''), move=(0, 4))

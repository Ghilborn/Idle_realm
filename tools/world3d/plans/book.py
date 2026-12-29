"""The drawings (see draw.py). One entry for each kind of building."""


def P(size, door, back, *floors, **k):
    return {'size': size, 'door': door, 'back': back, 'floors': list(floors), **k}


def F(names, rooms, doors, things, **k):
    return {'names': names, 'rooms': rooms.split(), 'doors': [d.strip() for d in doors.split(',') if d.strip()], 'things': [t.strip() for l in things.strip().splitlines() for t in l.split('#')[0].split(',') if t.strip()], **k}


BOOK = {}

BOOK['bowyer_drawn'] = P((11, 9), 4, 5, F({'s': 'shop_floor', 'w': 'workshop', 'b': 'bedroom'}, """
sssssswww
sssssswww
sssssswww
sssssssss
sssssbbbb
sssssbbbb
sssssbbbb""", '6 2 E, 5 7 E', """
weapon_wall 1 0, rope_shelf 3 0 1x1, counter 1 2 S 3x1, counter_turn 4 2 S, counter_gate 4 1 S
target 6 0
fletching_bench 7 0, tool_rack 9 0, log_pile 9 2 W
weapon_rack 0 4, display_swords 2 5 S, log_pile 0 6
bed 6 5 S 1x2, nightstand 7 5 S, wardrobe 8 5 S, chest 9 5 S, reading_chair 9 7 W
"""), types=['bowyer'])

BOOK['inn_drawn'] = P((17, 12), 8, 10, F({'t': 'taproom', 'a': 'guest_room', 'b': 'guest_room', 'c': 'guest_room', 'k': 'kitchen'}, """
aaabbbccctkkkkk
aaabbbccctkkkkk
aaabbbccctttttt
aaabbbccctttttt
ttttttttttttttt
ttttttttttttttt
ttttttttttttttt
ttttttttttttttt
ttttttttttttttt
ttttttttttttttt""", '2 4 S, 5 4 S, 8 4 S, 13 2 S', """
bed 1 0 S 1x2, nightstand 2 0, wardrobe 3 0, chest 0 3, reading_chair 3 3 W
desk 4 0, washstand 5 0, bed 6 0 S 1x2, chest_low 4 3 E
bed 7 0 S 2x2, mirror 9 0, chest 9 3 W
stove 11 0, hutch 12 0, cask_rack 14 0, jar_shelf 15 0 1x1, kitchen_isle 14 2 S
bar_counter 11 4 S 4x1, stool 11 5 N, stool 12 5 N, stool 14 5 N
hearth 0 7, reading_chair 2 6 S, reading_chair 2 9 N, potted_tree 1 5
long_board 5 7, dining_bench 5 6 S, dining_bench 6 8 N
round_table 10 8, taproom_chair 9 8 E, taproom_chair 11 8 W, taproom_chair 10 7 S, taproom_chair 10 9 N
booth 14 8 W
couch 5 10 N, grain_barrel 1 10, floor_light 12 10
"""), types=['inn'])

BOOK['bank_drawn'] = P((13, 11), 4, 6, F({'t': 'counting_room', 'o': 'office', 'v': 'vault'}, """
ttttttttooo
ttttttttooo
ttttttttooo
ttttttttttt
tttttttvvvv
tttttttvvvv
tttttttvvvv
tttttttvvvv
tttttttvvvv""", '8 2 E, 10 4 S', """
bookshelf 1 0, desk 3 0, strongbox 5 0, bookshelf 7 0
desk 9 0, bookshelf 10 0, globe 11 0
bar_gate 1 4 S, counter 2 4 S 6x1
strongbox 8 5 S, strongbox 11 5 S, open_chest 8 6 E, strongbox 8 7 E, chest 8 8 E, chest_low 11 8 W, low_crates 11 9 W
couch 0 6, sideboard 0 8, potted_tree 1 9, carpet 4 6 S 1x3, reading_chair 7 7 W, reading_chair 7 9 W, table 7 8 S 1x1
"""), types=['bank'])

BOOK['jail_drawn'] = P((12, 11), 3, 5, F({'g': 'guard_room', 'x': 'dungeon_cells', 'y': 'dungeon_cells', 'z': 'dungeon_cells'}, """
ggggggxxxx
ggggggxxxx
ggggggxxxx
ggggggyyyy
ggggggyyyy
ggggggyyyy
ggggggzzzz
ggggggzzzz
ggggggzzzz""", '6 2 E, 6 5 E, 6 8 E', """
weapon_rack 1 0, desk 2 0, bookshelf 3 0, chest 4 0
hearth 0 4, study_table 3 4, chair 3 5 N, chair 4 3 S
weapon_stand 0 7, grain_barrel 1 9, low_crates 5 9 N
straw_heap 9 1 S, bucket 7 3, tub 10 3
straw_heap 10 4 S, bucket 7 6
straw_heap 7 9 E, chest_low 10 9 W
"""), types=['jail'])

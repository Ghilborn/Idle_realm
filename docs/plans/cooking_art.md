# Cooking: art still needed

Dishes use placeholder icons now (`icon` in `data/cooking.json` recipes: `salmon` for fish and meat dishes, `bandage` for plant and grain dishes; wheat uses `cloth`). No Blender work was done in this wave.

Needed (item icons, same style as `assets/rendered/items/`, 128 px, via `render_items.py`):

- One icon per recipe: grilled_fish, roast_meat, roast_game, berry_compote, fruit_salad, herb_tea, mushroom_stew, root_mash, bread, porridge, fish_chowder, herb_roast, hunters_stew, feast_platter.
- A masterwork variant (gold rim or garnish) shared by all dishes: dish ids ending in `x`.
- `wheat` item icon (sheaf).
- Optional: a cooking pose for the hero at the hearth (currently the `stance` animation), a steam/smoke effect over the hearth, and a small "eating" animation (the hero only shows a speech line now).
- HUD: a small meal icon beside the status bars (the gump shows the meal as text now).

Dish items are generated ids (`dish_<recipe>_h<hp>s<stamina>m<mana>[x]`); icons are looked up by the recipe, so each recipe icon covers every buff variant.

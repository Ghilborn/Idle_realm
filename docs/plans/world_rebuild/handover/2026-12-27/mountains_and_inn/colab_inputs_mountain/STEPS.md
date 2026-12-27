# Four mountain pictures for Colab

Each is 1024 x 1024 with a transparent background, one thing in the middle. TRELLIS uses the transparency as the cut-out.

1. Open the notebook you used for the other models and choose a GPU under Runtime > Change runtime type. The one in the repo is `tools/colab/trellis_image_to_glb_conda.ipynb`. The setup cells take about 20 to 30 minutes, once per session.
2. Use the settings saved in `tools/colab/gh1_settings.json`: SEED 1, TEXTURE 2048, SIMPLIFY 0.70, STEPS 20. The repo's notebook has 12 steps and SIMPLIFY 0.95; change the two "steps" numbers and SIMPLIFY by hand there.
3. If your notebook asks for several views (front, side, back), give only this one as the front.
4. Start with `mountain_cliff.png`. If it looks right, run `mountain_outcrop.png`, `mountain_boulder.png` and `mountain_spruce.png`.
5. Try SEED 1, 2 and 3 for the cliff and keep the best. The back is always invented.
6. Send the .glb files in the chat, zipped if needed (30 MB a file at most), or put them in `3d assets/Google Colab Assets/Outputs/Mountains/`.

Good to know
- The pictures are cut from the reference and enlarged: cliff 2 times, spruce 4.5, outcrop and boulder 5. They are a little soft. A larger original of the reference would give better models.
- A small tree stood before the cliff. It is painted over with the cliff's own rock.
- Trees with fine needles often come out as solid lumps. The cliff matters most; the spruce is the one to skip.
- Nothing here has been run through TRELLIS yet.

"""Drawing tests without Blender (2026-11-29 spec T08): python tests/draw_test.py  (exit 1 on a failure)
  L2  a brand character holding food: no black toon knob (#241726 fill) over the skin hand, the roll in brand ink
  L3  brand cards: walk / wave do not make new card keys (they are not drawn), so no identical PNGs are baked
  T08 neutral -> grin for the chef at u = 0, 0.2, 0.4, 0.7, 1: brows first, eyes change inside a blink, then the
      mouth and a head bounce; u = 0 / 1 are the plain expressions; blends; 10 frames of distinct drawings
  V02 (spec v2, 2026-11-29) the production roundrick cast: round white head with NO ears / nose / blush, ink #2b2524
      everywhere (no toon purple left), the face layer holds only ink features, the same 10-frame change works, the
      worker wears blue + brick red, the chef moss + dark red; people.STYLE is roundrick by default
These brand tests set people.STYLE = "brand" while they run (brand stays the regression reference).
"""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "blender", "draw"))
import brand, people, roundrick
from pen import Pen, INK as TOON_INK


def spy(expr, who="chef", v=0, **kw):
    """draw the chef with expr and record which eye / mouth kinds were drawn, the brow strokes and the head centre"""
    rec = {"eyes": [], "mouth": [], "brows": [], "head_y": None}
    e0, m0, mb0 = brand.eyes, brand.mouth, brand._morph_brows
    b0 = brand.brows

    def eyes(p, cx, ey, dx, kind, look=0.0, s=1.0):
        rec["eyes"].append(kind); rec["head_y"] = ey
        return e0(p, cx, ey, dx, kind, look, s)

    def mouth(p, kind, mx, my, s=1.0, hidden_top=False):
        rec["mouth"].append((kind, round(s, 3)))
        return m0(p, kind, mx, my, s, hidden_top)

    def brows(p, cx, by, dx, kind, s=1.0):
        rec["brows"].append(("plain", kind, round(by, 2)))
        return b0(p, cx, by, dx, kind, s)

    def morph(p, cx, by, dx, kb0, kb1, k, lift=0.0):
        rec["brows"].append(("morph", kb0, kb1, round(k, 3), round(lift, 2)))
        return mb0(p, cx, by, dx, kb0, kb1, k, lift)
    brand.eyes, brand.mouth, brand.brows, brand._morph_brows = eyes, mouth, brows, morph
    try:
        p = Pen()
        brand.draw_front(p, brand.outfit(who, v), expr=expr, **kw)
    finally:
        brand.eyes, brand.mouth, brand.brows, brand._morph_brows = e0, m0, b0, mb0
    rec["prims"] = p.prims
    return rec


class Drawing(unittest.TestCase):
    def setUp(self):
        self._style, people.STYLE = people.STYLE, "brand"

    def tearDown(self):
        people.STYLE = self._style

    def test_L2_held_food_keeps_the_skin_hand(self):
        key, draw = people.pose_key("chef", 0, 50, {"hands": [(-0.2, 1.02), (0.42, 1.4)], "hold": "croissant"})
        prims = draw()
        self.assertFalse([pr for pr in prims if pr[0] == "fill" and pr[2] == TOON_INK], "a #241726 dot still covers the hand")
        last_fill = [pr for pr in prims if pr[0] == "fill"][-1]
        self.assertEqual(last_fill[2], brand.outfit("chef", 0)["skin"], "the hand is drawn over the roll")
        self.assertTrue(any(pr[0] == "line" and pr[2] == brand.INK and pr[3][0] == 24 for pr in prims), "the roll is outlined in brand ink")

    def test_L3_walk_and_wave_make_no_new_cards(self):
        k = lambda o: people.pose_key("chef", 0, 50, o)[0]
        self.assertEqual(k({"walk": 0.0}), k({"walk": 0.5}))
        self.assertEqual(k({"wave": 0.0}), k({"wave": 1.0}))
        self.assertEqual(k({}), k({"walk": 0.25, "wave": 0.5}))

    def test_T08_brows_first_blink_then_mouth_and_bounce(self):
        mv = lambda u: {"from": "neutral", "to": "grin", "u": u}
        r = {u: spy(mv(u), blink=False) for u in (0.0, 0.2, 0.4, 0.7, 1.0)}
        plain0, plain1 = spy("neutral", blink=False), spy("grin", blink=False)
        # u = 0 / 1 are the plain expressions, stroke for stroke
        self.assertEqual(r[0.0]["prims"], plain0["prims"]); self.assertEqual(r[1.0]["prims"], plain1["prims"])
        # u = 0.2: only the brows move (they lift); eyes, mouth and head as at u = 0
        self.assertEqual(r[0.2]["eyes"], ["dot"]); self.assertEqual(r[0.2]["mouth"], [("flat", 1.0)])
        self.assertEqual(r[0.2]["head_y"], r[0.0]["head_y"])
        self.assertEqual(r[0.2]["brows"][0][0], "morph"); self.assertGreater(r[0.2]["brows"][0][4], 3.0)
        # u = 0.4: the eyes are shut (the blink hides the change of eye shape), mouth still the old one
        self.assertEqual(r[0.4]["eyes"], ["blink"]); self.assertEqual(r[0.4]["mouth"][0][0], "flat")
        # u = 0.7: new eyes, the new mouth opening (not yet full size), the head moved (bounce)
        self.assertEqual(r[0.7]["eyes"], ["happy"]); self.assertEqual(r[0.7]["mouth"][0][0], "grin")
        self.assertLess(r[0.7]["mouth"][0][1], 1.0)
        self.assertNotEqual(r[0.7]["head_y"], r[0.0]["head_y"])
        # every step of a 10-frame change is its own drawing
        steps = [json.dumps(spy(mv(i / 9), blink=False)["prims"]) for i in range(10)]
        self.assertEqual(len(set(steps)), 10)

    def test_T08_blend_and_card_keys(self):
        b = spy(("shock", "nervous", 0.4), who="towns", v=1)
        self.assertEqual(b["eyes"], ["wide"]); self.assertEqual(b["brows"][0][:3], ("morph", "high", "worried"))
        # people.pose_key: u quantised to tenths, so 0.41 and 0.44 share one card; 0.0 / 1.0 are the plain cards
        k = lambda e: people.pose_key("chef", 0, 50, {"expr": e, "blink": False})[0]
        self.assertEqual(k({"from": "neutral", "to": "grin", "u": 0.41}), k({"from": "neutral", "to": "grin", "u": 0.44}))
        self.assertEqual(k({"from": "neutral", "to": "grin", "u": 0.0}), k("neutral"))
        self.assertEqual(k({"from": "neutral", "to": "grin", "u": 1.0}), k("grin"))
        for name in ("focused", "wink"):
            self.assertIn(name, brand.FACES); self.assertIn("brow_y", brand.FACE_SPEC[name])
        self.assertEqual(len(people.DRAW_VERSION), 10)                     # cards are cached per drawing-code version


class Roundrick(unittest.TestCase):
    def draw(self, who="chef", v=0, **kw):
        p = Pen()
        roundrick.draw_front(p, roundrick.outfit(who, v), **kw)
        return p.prims

    def test_V02_default_style_and_palette(self):
        self.assertEqual(people.STYLE, "roundrick")
        self.assertIs(people.style_of("chef"), roundrick)
        chef, worker = roundrick.outfit("chef", 0), roundrick.outfit("worker", 0)
        self.assertEqual((chef["shirt"], chef["apron"], chef["neck"]), ("#efe8da", "#546b45", "#b83c3c"))
        self.assertEqual((worker["shirt"], worker["apron"]), ("#4d789e", "#c6483e"))
        self.assertEqual(roundrick.outfit("cook_vn", 0)["apron"], "#3d4147")

    def test_V02_round_head_no_ears_nose_blush_and_brand_ink(self):
        prims = self.draw()
        fills = [pr[2] for pr in prims if pr[0] == "fill"]
        self.assertIn(roundrick.HEAD, fills)
        for c in (brand.BLUSH, *brand.SKINS):                      # no blush, no skin-coloured ears or nose
            self.assertNotIn(c, fills)
        self.assertFalse([pr for pr in prims if pr[2] == TOON_INK], "an outline in the old toon purple")
        self.assertTrue(any(pr[0] == "line" and pr[2] == roundrick.INK for pr in prims))

    def test_V02_face_layer_is_only_ink_features(self):
        prims = self.draw(layer="face", expr="smug")
        self.assertTrue(prims)
        self.assertFalse([pr for pr in prims if pr[0] == "fill" and pr[2] in (roundrick.HEAD, "#efe8da", "#546b45")])
        cols = {pr[2] for pr in prims}
        self.assertTrue(cols <= {roundrick.INK, roundrick.MOUTH, roundrick.TONGUE, "#ffffff", "#8ac6ea"}, cols)

    def test_V02_expression_change_10_frames(self):
        steps = [json.dumps(self.draw(layer="face", expr={"from": "focused", "to": "grin", "u": i / 9})) for i in range(10)]
        self.assertEqual(len(set(steps)), 10)
        self.assertEqual(steps[0], json.dumps(self.draw(layer="face", expr="focused")))
        self.assertEqual(steps[-1], json.dumps(self.draw(layer="face", expr="grin")))
        k = lambda e: people.pose_key("chef", 0, 50, {"expr": e, "blink": False, "layer": "face"})[0]
        self.assertEqual(k({"from": "focused", "to": "grin", "u": 0.41}), k({"from": "focused", "to": "grin", "u": 0.44}))
        for name in ("smug", "focused", "deadpan", "grin", "shock", "annoyed"):
            self.assertIn(name, roundrick.FACES)

    def test_V02_side_drawing_and_sway(self):
        p = Pen()
        roundrick.draw_side(p, roundrick.outfit("chef", 0), phase=0.25)
        a = json.dumps(p.prims)
        p2 = Pen()
        roundrick.draw_side(p2, roundrick.outfit("chef", 0), phase=0.25, cloth_sway=1.0)
        self.assertNotEqual(a, json.dumps(p2.prims))
        self.assertFalse([pr for pr in p.prims if pr[2] == TOON_INK])


if __name__ == "__main__":
    unittest.main(verbosity=2)

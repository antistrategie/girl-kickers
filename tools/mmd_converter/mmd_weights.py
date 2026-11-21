"""Turn an MMD model's own skin weights into DK2 (Bip001) weights.

Body bones map by their standard MMD names. Other bones (hair, hats, bags, sleeves) take the
DK2 bone of the first mapped ancestor. Cloth chains (capes, skirts) have nothing to follow in
DK2, so they get smooth weights by height: chest at the top, pelvis at the waist, and up to
CLOTH_THIGH of the thigh on that side by the knee.
"""

SIDES = {"L": "L", "R": "R"}
CLOTH = ("Cape", "Skirt")
CLOTH_THIGH = 0.5
# DK2 joint heights (the roster skeleton, 1.92 m tall).
SPINE1_Z, PELVIS_Z, KNEE_Z = 1.296, 0.957, 0.625
SIDE_BLEND = (
    0.06  # half width of the left/right crossover at the middle of the body, metres
)

CORE = {
    "全ての親": "Pelvis",
    "センター": "Pelvis",
    "グルーブ": "Pelvis",
    "腰": "Pelvis",
    "下半身": "Pelvis",
    "上半身": "Spine",
    "上半身2": "Spine1",
    "上半身3": "Spine1",
    "首": "Neck",
    "頭": "Head",
}
PER_SIDE = {
    "腰キャンセル": "Pelvis",
    "足": "{s} Thigh",
    "足D": "{s} Thigh",
    "ひざ": "{s} Calf",
    "ひざD": "{s} Calf",
    "足首": "{s} Foot",
    "足首D": "{s} Foot",
    "足先EX": "{s} Toe0",
    "つま先": "{s} Toe0",
    "肩P": "{s} Clavicle",
    "肩": "{s} Clavicle",
    "肩C": "{s} Clavicle",
    "腕": "{s} UpperArm",
    "腕捩": "{s} UpperArm",
    "腕捩1": "{s} UpperArm",
    "腕捩2": "{s} UpperArm",
    "腕捩3": "{s} UpperArm",
    "ひじ": "{s} Forearm",
    "手捩": "{s} Forearm",
    "手捩1": "{s} Forearm",
    "手捩2": "{s} Forearm",
    "手捩3": "{s} Forearm",
    "手首": "{s} Hand",
    "親指０": "{s} Finger0",
    "親指１": "{s} Finger0",
    "親指２": "{s} Finger01",
    "人指１": "{s} Finger1",
    "人指２": "{s} Finger11",
    "人指３": "{s} Finger11",
    "中指１": "{s} Finger2",
    "中指２": "{s} Finger21",
    "中指３": "{s} Finger21",
    "薬指１": "{s} Finger2",
    "薬指２": "{s} Finger21",
    "薬指３": "{s} Finger21",
    "小指１": "{s} Finger2",
    "小指２": "{s} Finger21",
    "小指３": "{s} Finger21",
}


def direct(name):
    if name in CORE:
        return "Bip001 " + CORE[name]
    base, dot, side = name.rpartition(".")
    if dot and side in SIDES and base in PER_SIDE:
        return "Bip001 " + PER_SIDE[base].format(s=SIDES[side])
    return None


def bone_map(armature):
    """{MMD bone: DK2 bone or "CLOTH"}, walking up to the first mapped ancestor."""
    out = {}
    for b in armature.data.bones:
        p, cloth = b, False
        while p is not None:
            if any(c in p.name for c in CLOTH):
                cloth = True
            d = direct(p.name)
            if d:
                break
            p = p.parent
        out[b.name] = "CLOTH" if cloth else (d or "Bip001 Pelvis")
    return out


def clamp(x):
    return max(0.0, min(1.0, x))


def cloth_weights(co):
    x, z = co.x, co.z
    if z >= SPINE1_Z - 0.1:
        return {"Bip001 Spine1": 1.0}
    if z >= PELVIS_Z:
        t = (z - PELVIS_Z) / (SPINE1_Z - 0.1 - PELVIS_Z)
        return {"Bip001 Spine1": t, "Bip001 Pelvis": 1 - t}
    t = CLOTH_THIGH * clamp((PELVIS_Z - z) / (PELVIS_Z - KNEE_Z))
    left = clamp(0.5 + x / (2 * SIDE_BLEND))
    return {
        "Bip001 Pelvis": 1 - t,
        "Bip001 L Thigh": t * left,
        "Bip001 R Thigh": t * (1 - left),
    }


def remap(mesh, mapping):
    """Replace the mesh's MMD vertex groups with DK2 ones. Call after the mesh is at its final
    scale, since cloth weights come from vertex positions."""
    old = {g.index: g.name for g in mesh.vertex_groups}
    totals = []
    for v in mesh.data.vertices:
        w = {}
        for g in v.groups:
            tgt = mapping.get(old[g.group])
            if tgt is None or g.weight <= 0:
                continue
            if tgt == "CLOTH":
                for k, cw in cloth_weights(mesh.matrix_world @ v.co).items():
                    w[k] = w.get(k, 0) + cw * g.weight
            else:
                w[tgt] = w.get(tgt, 0) + g.weight
        s = sum(w.values())
        totals.append(
            {k: x / s for k, x in w.items() if x > 1e-4}
            if s > 0
            else {"Bip001 Pelvis": 1.0}
        )
    for g in list(mesh.vertex_groups):
        mesh.vertex_groups.remove(g)
    groups = {}
    for i, w in enumerate(totals):
        for k, x in w.items():
            if k not in groups:
                groups[k] = mesh.vertex_groups.new(name=k)
            groups[k].add([i], x, "REPLACE")
    cloth = sum(1 for n in mapping.values() if n == "CLOTH")
    print(f"remapped MMD weights onto {len(groups)} DK2 bones ({cloth} cloth bones)")

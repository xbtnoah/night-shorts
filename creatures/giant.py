"""The giant from the example film. Copy this file to make another monster, then: python make.py build --creature NAME

MORPHS names are MakeHuman target files (0 = off, 1 = full, values above 1 exaggerate). The full list is in
https://github.com/makehumancommunity/makehuman/tree/master/makehuman/data/targets (names without ".target")."""
HEIGHT = 36.                         # metres
BASE = {                             # who he starts from
    'macrodetails/caucasian-male-old': .6,
    'macrodetails/african-male-young': .4,
    'macrodetails/universal-male-old-maxmuscle-maxweight': .75,
    'macrodetails/universal-male-young-maxmuscle-averageweight': .35,
}
MORPHS = {
    'head/head-fat-incr': 0.5,
    'head/head-age-incr': 1,
    'head/head-square': 0.15,
    'head/head-oval': 0.3,
    'forehead/forehead-nubian-incr': 0.6,
    'forehead/forehead-scale-vert-decr': 0.4,
    'forehead/forehead-trans-backward': 1,
    'eyebrows/eyebrows-trans-down': 0.25,
    'eyebrows/eyebrows-trans-forward': 0.6,
    'eyebrows/eyebrows-angle-down': 0.6,
    'nose/nose-scale-horiz-incr': 1,
    'nose/nose-scale-depth-incr': 0.7,
    'nose/nose-hump-incr': 0.9,
    'nose/nose-volume-incr': 1,
    'nose/nose-flaring-incr': 0.8,
    'nose/nose-width2-incr': 0.8,
    'nose/nose-width3-incr': 0.6,
    'nose/nose-point-down': 0.4,
    'mouth/mouth-scale-horiz-incr': 1,
    'mouth/mouth-lowerlip-volume-incr': 0.8,
    'mouth/mouth-lowerlip-height-incr': 0.6,
    'mouth/mouth-angles-down': 0.7,
    'mouth/mouth-laugh-lines-in': 1,
    'chin/chin-width-incr': 1,
    'chin/chin-bones-incr': 1,
    'chin/chin-prognathism-incr': 1,
    'chin/chin-height-incr': 0.5,
    'chin/chin-prominent-incr': 0.6,
    'neck/neck-scale-horiz-incr': 1,
    'neck/neck-scale-depth-incr': 1,
    'neck/neck-double-incr': 1,
    'neck/neck-scale-vert-decr': 1,
    'neck/neck-back-scale-depth-incr': 1,
    'stomach/stomach-pregnant-incr': 0.55,
    'torso/torso-scale-horiz-incr': 0.8,
    'torso/torso-scale-depth-incr': 0.7,
    'torso/torso-muscle-dorsi-incr': 0.8,
    'armslegs/upperlegs-height-decr': 1,
    'armslegs/lowerlegs-height-decr': 1,
}
BOTH_SIDES = {
    'eyes/%s-eye-bag-incr': 1,
    'eyes/%s-eye-bag-out': 1,
    'eyes/%s-eye-scale-incr': 0.5,
    'eyes/%s-eye-height2-incr': 0.7,
    'eyes/%s-eye-push1-in': 0.1,
    'eyes/%s-eye-eyefold-convex': 1,
    'eyes/%s-eye-eyefold-down': 0.6,
    'eyes/%s-eye-corner2-down': 0.7,
    'cheek/%s-cheek-bones-incr': 1,
    'cheek/%s-cheek-inner-decr': 0.6,
    'cheek/%s-cheek-trans-down': 0.6,
    'armslegs/%s-hand-scale-incr': 1,
    'armslegs/%s-hand-fingers-diameter-incr': 1,
    'armslegs/%s-foot-scale-incr': 1,
    'armslegs/%s-lowerarm-muscle-incr': 1,
    'armslegs/%s-lowerarm-scale-horiz-incr': 1,
    'armslegs/%s-upperarm-shoulder-muscle-incr': 1,
    'armslegs/%s-lowerarm-scale-vert-incr': 1,
    'armslegs/%s-upperarm-scale-vert-incr': 1,
    'armslegs/%s-lowerleg-muscle-incr': 0.7,
}       # %s becomes l and r
SCALE = dict(head=(1.62, 1.50, 1.60), hand=(1.62, 1.62, 1.62), foot=(1.6, 1.3, 1.5), legs=.80)      # size of parts, width / height / depth
THICK = dict(torso=1.30, belly=1.16, neck=1.45, shoulder=1.25, upperarm=1.42, forearm=1.45, thigh=1.32, shin=1.38)
SKIN = ((.155, .105, .078), (.20, .155, .115))        # two tones, linear RGB
SKIN_RED = (.17, .055, .038)                           # blotches
HAIR = ((.012, .008, .006), (.060, .038, .024))        # darkest and lightest strand
HAIR_COUNT = dict(scalp=22000, beard=20000, handh=15000, armh=30000, back=7000, skirt=26000, chest=4000, legs=4500)

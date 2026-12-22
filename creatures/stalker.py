"""A starved, pale thing with arms that are too long. Same skeleton as the giant, so it plays the same choreography."""
HEIGHT = 36.
BASE = {
    'macrodetails/caucasian-male-old': 1,
    'macrodetails/universal-male-old-averagemuscle-minweight': 1.15,
}
MORPHS = {
    'head/head-fat-decr': 1, 'head/head-age-incr': 1.2, 'head/head-oval': .6, 'head/head-scale-vert-incr': .8,
    'forehead/forehead-scale-vert-incr': .8, 'forehead/forehead-temple-decr': 1,
    'eyebrows/eyebrows-trans-forward': .6,
    'nose/nose-scale-horiz-decr': .8, 'nose/nose-volume-decr': 1, 'nose/nose-scale-depth-decr': .8, 'nose/nose-point-up': .5,
    'mouth/mouth-scale-horiz-incr': 1.6, 'mouth/mouth-upperlip-volume-decr': 1, 'mouth/mouth-lowerlip-volume-decr': 1, 'mouth/mouth-angles-up': 1,
    'chin/chin-width-decr': .6, 'chin/chin-height-incr': .6, 'chin/chin-bones-decr': .6,
    'neck/neck-scale-horiz-decr': .6, 'neck/neck-scale-vert-incr': .6,
    'stomach/stomach-tone-incr': 1, 'torso/torso-scale-horiz-decr': .4,
}
BOTH_SIDES = {
    'eyes/%s-eye-scale-incr': 1.3, 'eyes/%s-eye-height2-incr': 1.2, 'eyes/%s-eye-bag-incr': 1, 'eyes/%s-eye-push1-in': .5,
    'cheek/%s-cheek-bones-incr': 1, 'cheek/%s-cheek-volume-decr': 1.2, 'cheek/%s-cheek-inner-decr': 1,
    'armslegs/%s-hand-fingers-length-incr': 1.5, 'armslegs/%s-hand-scale-incr': 1, 'armslegs/%s-foot-scale-incr': .6,
    'armslegs/%s-lowerarm-scale-vert-incr': 1.6, 'armslegs/%s-upperarm-scale-vert-incr': 1.2,
}
SCALE = dict(head=(1.30, 1.42, 1.34), hand=(1.45, 1.45, 1.45), foot=(1.35, 1.1, 1.35), legs=.92)
THICK = dict(torso=1.05, belly=.95, neck=1.0, shoulder=1.05, upperarm=1.05, forearm=1.05, thigh=1.02, shin=1.05)
SKIN = ((.30, .27, .24), (.40, .37, .33))
SKIN_RED = (.26, .11, .09)
HAIR = ((.02, .02, .02), (.10, .095, .09))
HAIR_COUNT = dict(scalp=2600, beard=40, mous=20, brow=20, handh=500, armh=900, back=300, skirt=26000, chest=60, legs=300)

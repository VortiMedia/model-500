# Build the set rig inside a running TouchDesigner. Run through execute_python_script:
#   import os;exec(open(os.path.expanduser('~/model-500/skills/model-500-stream/scripts/build_rig.py')).read())
# Set RIG_TEST=1 first for noise and a tone in place of the camera and the mixer.
# Set RIG_OUT='/some/folder' first to change the output folder.
# Safe to run twice: the MCP server can run the last line of a script again.
# All helpers stay inside build(): exec with separate locals hides top-level names from functions.

EXT = r'''
import os, time

def levels():
    """RMS per channel, 1-based, for the audio CHOP right now."""
    mix = me.parent().op('mix')
    mix.cook(force=True)
    data = mix.numpyArray()
    return {i + 1: round(float((data[i] ** 2).mean() ** 0.5), 5) for i in range(mix.numChans)}

def pick(a, b):
    """Send channels a and b, 1-based, to the recording."""
    mix = me.parent().op('mix')
    sel = me.parent().op('sel')
    sel.par.channames = '{} {}'.format(mix[a - 1].name, mix[b - 1].name)
    return sel.par.channames.eval()

def rec(on=True):
    """Start or stop the recording. A repeat call changes nothing."""
    r = me.parent().op('rec')
    if bool(r.par.record.eval()) == bool(on):
        return r.par.file.eval()
    if on:
        folder = me.parent().fetch('outdir', '')
        if not folder:
            folder = os.path.expanduser('~/Movies/Footage/' + time.strftime('%b%d') + '_set')
        os.makedirs(folder, exist_ok=True)
        r.par.file = os.path.join(folder, time.strftime('%b%d_set_%H%M%S') + '.mov')
    r.par.record = bool(on)
    return r.par.file.eval()
'''

PULL = '''
def onFrameStart(frame):
    for name in ('sel', 'rec', 'syphon'):
        op(name).cook(force=True)
    return
'''


def build(test, outdir):
    import json
    import re
    root = op('/project1')
    old = root.op('set_rig')
    if old is not None:
        if old.op('rec') is not None and old.op('rec').par.record.eval():
            print(json.dumps({'ok': False, 'error': 'recording is on, rig not rebuilt'}))
            return

    def choose(par, pattern):
        for name, label in zip(par.menuNames, par.menuLabels):
            if re.search(pattern, label, re.I):
                return name, label
        return None, None

    # Read the device menus first, so a missing device changes nothing in the project.
    probe = root.create(baseCOMP, '_set_rig_probe')
    try:
        vp = probe.create(videodeviceinTOP, 'v')
        ap = probe.create(audiodeviceinCHOP, 'a')
        vp.par.active = False
        ap.par.active = False
        vp.par.refreshdevices.pulse()
        ap.par.refresh.pulse()
        cam_dev, cam_label = choose(vp.par.device, r'osmo|dji|usb video')
        mix_dev, mix_label = choose(ap.par.device, r'djm')
        cams, mics = list(vp.par.device.menuLabels), list(ap.par.device.menuLabels)
    finally:
        probe.destroy()
    if not test and not (cam_dev and mix_dev):
        print(json.dumps({'ok': False, 'camera': cam_label, 'audio': mix_label,
                          'camera_choices': cams, 'audio_choices': mics}))
        return

    if old is not None:
        old.destroy()
    rig = root.create(baseCOMP, 'set_rig')
    xs = [c.nodeX for c in root.children if c != rig]
    rig.nodeX = max(xs) + 300 if xs else 0
    rig.store('outdir', outdir or '')

    if test:
        cam = rig.create(noiseTOP, 'cam')
        cam.par.outputresolution = 'custom'
        cam.par.resolutionw, cam.par.resolutionh = 1920, 1080
        cam.par.tz.expr = 'absTime.seconds'
        mix = rig.create(audiooscillatorCHOP, 'mix')
    else:
        cam = rig.create(videodeviceinTOP, 'cam')
        cam.par.allowfallback = False
        cam.par.device = cam_dev
        mix = rig.create(audiodeviceinCHOP, 'mix')
        mix.par.device = mix_dev
        mix.par.ratemode = 'auto'
        mix.par.format = 'multichannel'
        mix.par.numchan = 8

    sel = rig.create(selectCHOP, 'sel')
    sel.inputConnectors[0].connect(mix)
    sel.par.channames = '*' if test else ''
    fit = rig.create(fitTOP, 'fit')
    fit.inputConnectors[0].connect(cam)
    fit.par.outputresolution = 'custom'
    fit.par.resolutionw, fit.par.resolutionh = 1280, 720
    out = rig.create(nullTOP, 'out')
    out.inputConnectors[0].connect(fit)

    rec = rig.create(moviefileoutTOP, 'rec')
    rec.inputConnectors[0].connect(out)
    rec.par.type = 'movie'
    rec.par.moviecontainer = 'mov'
    rec.par.videocodec = 'prores'
    rec.par.videocodectype = 'prores422proxy'
    rec.par.videopixelformat = 'yuv422'
    rec.par.fps = 30
    rec.par.audiochop = sel.path
    rec.par.audiocodec = 'pcm24'
    rec.par.record = False

    syphon = rig.create(syphonspoutoutTOP, 'syphon')
    syphon.inputConnectors[0].connect(out)
    syphon.par.sendername = 'set_rig'

    ext = rig.create(textDAT, 'ext')
    ext.text = EXT
    pull = rig.create(executeDAT, 'pull')
    pull.text = PULL
    pull.par.framestart = True
    pull.par.active = True

    # The Osmo sends 30 fps. A lower cook rate leaves more CPU for rekordbox. It is not saved unless the project is saved.
    project.cookRate = 30

    for i, n in enumerate(rig.children):
        n.nodeX, n.nodeY = i * 180, 0

    if not test:
        ext.module.pick(1, 2)

    print(json.dumps({'ok': True, 'test': bool(test), 'camera': cam_label, 'audio': mix_label,
                      'audio_rate': mix.rate, 'channels': mix.numChans,
                      'codec': rec.par.videocodectype.eval(), 'size': [fit.width, fit.height],
                      'errors': [[c.name, c.errors(), c.warnings()] for c in rig.children
                                 if c.errors() or c.warnings()]}))


build('RIG_TEST' in dir(), RIG_OUT if 'RIG_OUT' in dir() else '')

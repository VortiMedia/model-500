# Machine-vision look for a set clip. Footage stays clean and cold. Only drops and stutters add marks.
# Hairline optical-flow vectors and fine particles follow real motion. Stutters freeze moving blocks. No text.
# A label logo on a small CRT panel pulses on the kick, only if the user supplies a logo. Set VEC_LOGO to a PNG with ink in alpha.
# Build:  import os;VEC_CLIP='/path/clip.mp4';VEC_EVENTS='/path/events.tsv';VEC_LOGO='/path/logo.png';exec(open(os.path.expanduser('~/model-500/skills/model-500-stream/scripts/vec_rig.py')).read())
# Render: op('/project1/set_vec/ext').module.render(start_s, secs, '/path/out.mov')   then mux audio with ffmpeg.
# Loop:   op('/project1/set_vec/ext').module.loop(start_s, secs)   plays the rig live. stop() ends it.
# Tune:   op('/project1/set_vec').store(key, value). Keys are in TUNE.

W, H = 1280, 720
# vec_min sits above the flow noise: on a wide shot, 90% of flow is under 0.02 and 99.9% is under 0.23.
# dots is the opacity of particles and vector origin points.
TUNE = {'vec_gain': 90.0, 'vec_min': 0.05, 'emit': 0.03, 'freeze': 0.55, 'dots': 0.4}

EXT = r'''
def tick():
    """Advance one source frame during a render or a live loop."""
    rig = me.parent()
    if rig.fetch('looping', False):
        n = max(rig.fetch('loop_len', 1), 1)
        show(rig.fetch('loop_start', 0) + int(absTime.seconds * rig.op('clip').rate) % n)
        return
    if not rig.fetch('playing', False):
        return
    f = rig.fetch('f', 0) + 1
    if f > rig.fetch('end', 0):
        rig.op('rec').par.record = False
        rig.store('playing', False)
        project.realTime = True
        project.cookRate = rig.fetch('old_rate', 60)
        return
    if f == rig.fetch('start', 0):
        rig.op('rec').par.record = True
    show(f)

def show(f):
    """Put the clip and the event curves on source frame f."""
    rig = me.parent()
    rig.store('f', f)
    ev = rig.op('ev')
    row = min(max(int(f), 0), ev.numRows - 1)
    now = rig.op('now')
    now.par.const0value = f
    now.par.const1value = float(ev[row, 0].val)
    now.par.const2value = float(ev[row, 1].val)
    now.par.const3value = float(ev[row, 2].val) if ev.numCols > 2 else 0.0

def loop(start_s, secs):
    """Play a span live at the source frame rate. No file is written."""
    rig = me.parent()
    if rig.fetch('playing', False):
        return 'rendering'
    fps = rig.op('clip').rate
    rig.store('loop_start', int(start_s * fps))
    rig.store('loop_len', int(secs * fps))
    rig.store('looping', True)
    project.realTime = True
    project.cookRate = fps
    return 'looping'

def stop():
    """End a live loop."""
    me.parent().store('looping', False)
    return 'stopped'

def render(start_s, secs, path):
    """Render offline, frame by frame, at the source frame rate. A repeat call changes nothing."""
    rig = me.parent()
    if rig.fetch('playing', False):
        return 'already rendering'
    rig.store('looping', False)
    clip = rig.op('clip')
    fps = clip.rate
    start = int(start_s * fps)
    rig.store('start', start)
    rig.store('end', start + int(secs * fps))
    rig.store('old_rate', project.cookRate)
    rig.op('rec').par.file = path
    rig.op('rec').par.fps = fps
    project.cookRate = fps
    project.realTime = False
    show(max(start - 48, 0))
    rig.store('playing', True)
    return path
'''

PULL = '''
def onFrameStart(frame):
    op('ext').module.tick()
    return

def onFrameEnd(frame):
    if parent().fetch('playing', False):
        op('rec').cook(force=True)
    return
'''

COMMON = r'''
out vec4 fragColor;
const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
'''

# Lucas-Kanade optical flow. Output: flow in low-res pixels per frame.
FLOW = COMMON + r'''
#define L(i, uv) dot(texture(sTD2DInputs[i], uv).rgb, LUMA)
void main() {
    vec2 px = uTD2DInfos[0].res.xy;
    float a = 0.0, b = 0.0, c = 0.0, d = 0.0, e = 0.0;
    for (int y = -3; y <= 3; y++) {
        for (int x = -3; x <= 3; x++) {
            vec2 uv = vUV.st + vec2(x, y) * px;
            float ix = (L(0, uv + vec2(px.x, 0.0)) - L(0, uv - vec2(px.x, 0.0))) * 0.5;
            float iy = (L(0, uv + vec2(0.0, px.y)) - L(0, uv - vec2(0.0, px.y))) * 0.5;
            float it = L(0, uv) - L(1, uv);
            a += ix * ix; b += ix * iy; c += iy * iy; d += ix * it; e += iy * it;
        }
    }
    float det = a * c - b * b;
    float tr = a + c;
    float minEig = 0.5 * (tr - sqrt(max(tr * tr - 4.0 * det, 0.0)));
    vec2 f = vec2(0.0);
    if (minEig > 0.012) f = -vec2(c * d - b * e, a * e - b * d) / det;
    f = clamp(f, vec2(-8.0), vec2(8.0));
    f = mix(f, texture(sTD2DInputs[2], vUV.st).xy, 0.62);
    fragColor = vec4(f, minEig, 1.0);
}
'''

VECTORS = COMMON + r'''
uniform float uDrop;
uniform float uGain;
uniform float uMin;
uniform float uDots;
const float CELL = 22.0;
float seg(vec2 p, vec2 a, vec2 b) {
    vec2 pa = p - a, ba = b - a;
    return length(pa - ba * clamp(dot(pa, ba) / max(dot(ba, ba), 1e-5), 0.0, 1.0));
}
void main() {
    vec2 res = uTDOutputInfo.res.zw;
    vec2 p = vUV.st * res;
    vec2 c = floor(p / CELL);
    float ink = 0.0;
    if (uDrop > 0.004) {
        for (int y = -2; y <= 2; y++) {
            for (int x = -2; x <= 2; x++) {
                vec2 o = (c + vec2(x, y) + 0.5) * CELL;
                vec2 uv = o / res;
                vec2 d = 1.5 * uTD2DInfos[0].res.xy;
                vec2 f = 0.2 * (texture(sTD2DInputs[0], uv).xy + texture(sTD2DInputs[0], uv + vec2(d.x, 0.0)).xy
                    + texture(sTD2DInputs[0], uv - vec2(d.x, 0.0)).xy + texture(sTD2DInputs[0], uv + vec2(0.0, d.y)).xy
                    + texture(sTD2DInputs[0], uv - vec2(0.0, d.y)).xy);
                float m = length(f);
                if (m < uMin) continue;
                vec2 v = f * uGain;
                float len = length(v);
                if (len > CELL * 1.3) v *= CELL * 1.3 / len;
                float line = smoothstep(0.85, 0.15, seg(p, o, o + v));
                float dot_ = smoothstep(1.5, 0.7, length(p - o));
                ink = max(ink, max(line * 0.75, dot_ * uDots) * smoothstep(uMin, uMin * 2.5, m));
            }
        }
    }
    ink *= smoothstep(0.0, 0.5, uDrop);
    fragColor = TDOutputSwizzle(vec4(vec3(ink), ink));
}
'''

# State texture: x, y (y in 0..0.5625), life, seed.
PARTICLES = COMMON + r'''
uniform float uDrop;
uniform float uFrame;
uniform float uEmit;
uniform float uMin;
const float ASPECT = 0.5625;
void main() {
    ivec2 ip = ivec2(gl_FragCoord.xy);
    vec4 s = texelFetch(sTD2DInputs[0], ip, 0);
    if (s.z > 0.0) {
        vec2 uv = vec2(s.x, s.y / ASPECT);
        vec2 f = texture(sTD2DInputs[1], uv).xy / 320.0;
        s.xy += vec2(f.x, f.y * ASPECT) * 2.2;
        s.xy += (vec2(hash(vec2(s.w, uFrame)), hash(vec2(uFrame, s.w))) - 0.5) * 0.0006;
        s.z -= 1.0 / (30.0 + 60.0 * s.w);
    } else {
        s.z = 0.0;
        vec2 seed = vUV.st + mod(uFrame, 512.0) * 0.0173;
        if (hash(seed) < uEmit * uDrop) {
            vec2 q = vec2(hash(seed + 1.3), hash(seed + 2.7));
            if (length(texture(sTD2DInputs[1], q).xy) > uMin * 1.6) {
                s = vec4(q.x, q.y * ASPECT, 1.0, hash(seed + 4.1));
            }
        }
    }
    fragColor = s;
}
'''

# Stutter: moving 16 px blocks hold an older frame, like a broken codec.
HOLD = COMMON + r'''
uniform float uStut;
uniform float uFrame;
uniform float uFreeze;
uniform float uMin;
const float BLOCK = 16.0;
void main() {
    vec2 res = uTDOutputInfo.res.zw;
    vec2 block = floor(vUV.st * res / BLOCK);
    vec2 center = (block + 0.5) * BLOCK / res;
    float m = length(texture(sTD2DInputs[2], center).xy);
    float chosen = step(hash(block + floor(uFrame / 3.0)), uFreeze);
    float freeze = uStut * chosen * step(uMin, m);
    vec3 col = mix(texture(sTD2DInputs[0], vUV.st).rgb, texture(sTD2DInputs[1], vUV.st).rgb, freeze);
    fragColor = vec4(col, 1.0);
}
'''

COMP = COMMON + r'''
uniform float uDrop;
uniform float uDots;
void main() {
    vec3 src = texture(sTD2DInputs[0], vUV.st).rgb;
    float y = pow(max(dot(src, LUMA), 0.0), 0.8);
    vec3 col = mix(vec3(y), pow(max(src, 0.0), vec3(0.8)), 0.1) * vec3(0.90, 0.97, 1.03);
    col *= 1.0 - 0.22 * uDrop;
    const vec3 INK = vec3(0.86, 0.95, 1.0);
    float ink = texture(sTD2DInputs[1], vUV.st).a;
    float dots = texture(sTD2DInputs[2], vUV.st).a;
    col = mix(col, INK, clamp(ink * 0.85 + dots * uDots, 0.0, 1.0));
    fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
'''

# Label on a small CRT panel. Positive image, so the eyes stay right. No RGB split: the look is cold phosphor.
CRT = COMMON + r'''
uniform float uKick;
uniform float uDrop;
uniform float uFrame;
const vec4 BOX = vec4(40.0, 480.0, 151.0, 200.0);
const float PI = 3.14159265;
void main() {
    vec2 p = vUV.st * uTDOutputInfo.res.zw;
    vec2 c = (p - BOX.xy) / BOX.zw * 2.0 - 1.0;
    vec2 cv = c * (1.0 + 0.03 * dot(c, c));
    vec2 e = abs(cv);
    if (max(e.x, e.y) > 1.0) {
        fragColor = vec4(0.0);
        return;
    }
    float t = uFrame / 24.0;
    vec2 q = cv * 0.5 + 0.5;
    float band = smoothstep(0.07, 0.0, abs(q.y - (1.0 - fract(t * 0.13))));
    q.x += band * 0.005 * sin(q.y * 90.0 + t * 30.0);
    float ink = texture(sTD2DInputs[0], q).a;
    float level = 0.42 + 0.46 * uKick + 0.1 * uDrop + 0.05 * band;
    float lum = mix(level, 0.02, ink);
    float scan = 0.74 + 0.26 * sin(p.y * 2.0 * PI / 3.0);
    float flick = 0.975 + 0.025 * hash(vec2(uFrame, 1.0));
    float tube = smoothstep(1.55, 0.45, length(c));
    float grain = (hash(p + uFrame) - 0.5) * 0.035;
    vec3 col = vec3(0.86, 0.95, 1.0) * max(lum * scan * flick * tube + grain, 0.0);
    float edge = smoothstep(1.0, 0.975, max(e.x, e.y));
    fragColor = TDOutputSwizzle(vec4(col * edge, edge));
}
'''

BUG = COMMON + r'''
uniform float uKick;
void main() {
    vec3 base = texture(sTD2DInputs[0], vUV.st).rgb;
    vec4 panel = texture(sTD2DInputs[1], vUV.st);
    vec3 glow = texture(sTD2DInputs[2], vUV.st).rgb;
    vec3 col = base * (1.0 - panel.a) + panel.rgb;
    col += glow * (0.28 + 0.5 * uKick) * (1.0 - panel.a);
    fragColor = TDOutputSwizzle(vec4(col, 1.0));
}
'''


def build(clip, events, logo=None):
    import json
    root = op('/project1')
    old = root.op('set_vec')
    if old is not None:
        if old.fetch('playing', False):
            print(json.dumps({'ok': False, 'error': 'rendering, rig not rebuilt'}))
            return
        old.destroy()
    rig = root.create(baseCOMP, 'set_vec')
    rig.nodeX = max(c.nodeX for c in root.children if c != rig) + 300
    for k, v in TUNE.items():
        rig.store(k, v)

    def size(n, w=W, h=H, fmt=None):
        n.par.outputresolution = 'custom'
        n.par.resolutionw, n.par.resolutionh = w, h
        if fmt:
            n.par.format = fmt

    def glsl(name, text, inputs, uniforms, w=W, h=H, fmt='rgba8fixed'):
        n = rig.create(glslTOP, name)
        d = rig.create(textDAT, name + '_px')
        d.text = text
        n.par.pixeldat = d.path
        size(n, w, h, fmt)
        for i, src in enumerate(inputs):
            n.inputConnectors[i].connect(src)
        n.seq.vec.numBlocks = max(len(uniforms), 1)
        for i, (u, expr) in enumerate(uniforms):
            getattr(n.par, 'vec{}name'.format(i)).val = u
            getattr(n.par, 'vec{}valuex'.format(i)).expr = expr
        return n

    def feedback(name, target, like):
        f = rig.create(feedbackTOP, name)
        f.inputConnectors[0].connect(like)
        f.par.top = target.path
        return f

    ev = rig.create(tableDAT, 'ev')
    with open(events) as fh:
        ev.text = fh.read()
    now = rig.create(constantCHOP, 'now')
    now.par.const0name, now.par.const1name, now.par.const2name, now.par.const3name = 'f', 'drop', 'stut', 'kick'

    c = rig.create(moviefileinTOP, 'clip')
    c.par.file = clip
    c.par.playmode = 'specify'
    c.par.indexunit = 'indices'
    c.par.index.expr = "op('now')['f']"
    size(c)
    lo = rig.create(resolutionTOP, 'lo')
    lo.inputConnectors[0].connect(c)
    size(lo, 320, 180)
    lo_prev = feedback('lo_prev', lo, lo)

    tune = lambda key: "parent().fetch('{}', {})".format(key, TUNE[key])
    drop, stut, frame = "op('now')['drop']", "op('now')['stut']", "op('now')['f']"

    flow_seed = rig.create(constantTOP, 'flow_seed')
    size(flow_seed, 320, 180, 'rgba16float')
    flow_fb = rig.create(feedbackTOP, 'flow_fb')
    flow_fb.inputConnectors[0].connect(flow_seed)
    flow = glsl('flow', FLOW, [lo, lo_prev, flow_fb], [], 320, 180, 'rgba16float')
    flow_fb.par.top = flow.path

    vectors = glsl('vectors', VECTORS, [flow], [('uDrop', drop), ('uGain', tune('vec_gain')), ('uMin', tune('vec_min')),
                                                ('uDots', tune('dots'))])

    state_seed = rig.create(constantTOP, 'state_seed')
    size(state_seed, 128, 128, 'rgba32float')
    state_seed.par.alpha = 0
    state_fb = rig.create(feedbackTOP, 'state_fb')
    state_fb.inputConnectors[0].connect(state_seed)
    state = glsl('state', PARTICLES, [state_fb, flow],
                 [('uDrop', drop), ('uFrame', frame), ('uEmit', tune('emit')), ('uMin', tune('vec_min'))],
                 128, 128, 'rgba32float')
    state_fb.par.top = state.path

    geo = rig.create(geometryCOMP, 'dots')
    for child in list(geo.children):
        child.destroy()
    rect = geo.create(rectangleSOP, 'rect')
    rect.par.sizex, rect.par.sizey = 1.8 / W, 1.8 / W
    rect.render = True
    rect.display = True
    geo.par.instancing = True
    geo.par.instanceop = state.path
    geo.par.instancetx, geo.par.instancety = 'r', 'g'
    geo.par.instancesx, geo.par.instancesy = 'b', 'b'
    mat = rig.create(constantMAT, 'white')
    geo.par.material = mat.path
    cam = rig.create(cameraCOMP, 'cam')
    cam.par.projection = 'ortho'
    cam.par.orthowidth = 1
    cam.par.tx, cam.par.ty, cam.par.tz = 0.5, 0.28125, 5
    ren = rig.create(renderTOP, 'dots_render')
    size(ren, W, H, 'rgba8fixed')
    ren.par.camera = cam.path
    ren.par.geometry = geo.path
    ren.par.lights = ''
    ren.par.bgcolora = 0

    hold_seed = rig.create(constantTOP, 'hold_seed')
    size(hold_seed, W, H, 'rgba8fixed')
    hold_fb = rig.create(feedbackTOP, 'hold_fb')
    hold_fb.inputConnectors[0].connect(hold_seed)
    hold = glsl('hold', HOLD, [c, hold_fb, flow],
                [('uStut', stut), ('uFrame', frame), ('uFreeze', tune('freeze')), ('uMin', tune('vec_min'))])
    hold_fb.par.top = hold.path

    comp = glsl('comp', COMP, [hold, vectors, ren], [('uDrop', drop), ('uDots', tune('dots'))])
    last = comp
    if logo:
        kick = "op('now')['kick']"
        art = rig.create(moviefileinTOP, 'logo')
        art.par.file = logo
        art_lo = rig.create(resolutionTOP, 'logo_fit')
        art_lo.inputConnectors[0].connect(art)
        size(art_lo, 302, 400)
        crt = glsl('crt', CRT, [art_lo], [('uKick', kick), ('uDrop', drop), ('uFrame', frame)])
        crt_lo = rig.create(resolutionTOP, 'crt_lo')
        crt_lo.inputConnectors[0].connect(crt)
        size(crt_lo, 640, 360)
        crt_glow = rig.create(blurTOP, 'crt_glow')
        crt_glow.inputConnectors[0].connect(crt_lo)
        crt_glow.par.size = 14
        last = glsl('bug', BUG, [comp, crt, crt_glow], [('uKick', kick)])
    out = rig.create(nullTOP, 'out')
    out.inputConnectors[0].connect(last)

    rec = rig.create(moviefileoutTOP, 'rec')
    rec.inputConnectors[0].connect(out)
    rec.par.type = 'movie'
    rec.par.moviecontainer = 'mov'
    rec.par.videocodec = 'prores'
    rec.par.videocodectype = 'prores422'
    rec.par.videopixelformat = 'yuv422'
    rec.par.record = False

    ext = rig.create(textDAT, 'ext')
    ext.text = EXT
    pull = rig.create(executeDAT, 'pull')
    pull.text = PULL
    pull.par.framestart = True
    pull.par.frameend = True
    pull.par.active = True

    for i, n in enumerate(rig.children):
        n.nodeX, n.nodeY = (i % 7) * 170, -(i // 7) * 150
    ext.module.show(0)
    out.cook(force=True)
    print(json.dumps({'ok': True, 'rows': ev.numRows, 'clip_rate': c.rate,
                      'problems': [[n.name, n.errors(), n.warnings()] for n in rig.children
                                   if n.errors() or n.warnings()]}))


build(VEC_CLIP, VEC_EVENTS, globals().get('VEC_LOGO'))

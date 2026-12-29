"""An OpenGL ES 3 context without a window (Mesa) and a fragment shader run on one pixel of rgba32f"""
import ctypes as C, struct, sys
egl = C.CDLL('libEGL.so.1'); egl.eglGetProcAddress.restype = C.c_void_p; egl.eglGetProcAddress.argtypes = [C.c_char_p]
V = C.c_void_p; I = C.c_int
def fn(name, res, *a): p = egl.eglGetProcAddress(name.encode()); return C.CFUNCTYPE(res, *a)(p)
def init():
    d = fn('eglGetPlatformDisplayEXT', V, C.c_uint, V, V)(0x31DD, None, None)
    egl.eglInitialize.argtypes = [V, V, V]; assert egl.eglInitialize(d, None, None); egl.eglBindAPI(0x30A0)
    cfg = V(); n = I(); egl.eglChooseConfig.argtypes = [V, V, V, I, V]; egl.eglChooseConfig(d, (I*3)(0x3040, 0x40, 0x3038), C.byref(cfg), 1, C.byref(n))
    egl.eglCreateContext.argtypes = [V, V, V, V]; egl.eglCreateContext.restype = V; c = egl.eglCreateContext(d, cfg, None, (I*3)(0x3098, 3, 0x3038)); egl.eglMakeCurrent.argtypes = [V, V, V, V]; assert egl.eglMakeCurrent(d, None, None, c)
init(); G = {}
def gl(n, *a):
    f = G.get(n)
    if not f:
        f = C.CFUNCTYPE(C.c_uint, *[{float: C.c_float, int: C.c_ssize_t, bytes: C.c_char_p}.get(type(x), V) for x in a])(egl.eglGetProcAddress(n.encode())); G[n] = f
    return f(*a)
def one(n): x = C.c_uint(); gl(n, 1, C.cast(C.byref(x), V)); return x.value
def shader(kind, text):
    s = gl('glCreateShader', kind); t = C.c_char_p(text.encode()); gl('glShaderSource', s, 1, C.cast(C.byref(t), V), None); gl('glCompileShader', s); ok = I(); gl('glGetShaderiv', s, 0x8B81, C.cast(C.byref(ok), V))
    if not ok.value: b = C.create_string_buffer(4000); gl('glGetShaderInfoLog', s, 4000, None, C.cast(b, V)); raise Exception('compile '+b.value.decode())
    return s
tex = one('glGenTextures'); gl('glBindTexture', 0xDE1, tex); gl('glTexStorage2D', 0xDE1, 1, 0x8814, 1, 1); fb = one('glGenFramebuffers'); gl('glBindFramebuffer', 0x8D40, fb); gl('glFramebufferTexture2D', 0x8D40, 0x8CE0, 0xDE1, tex, 0); assert gl('glCheckFramebufferStatus', 0x8D40) == 0x8CD5
gl('glViewport', 0, 0, 1, 1); vao = one('glGenVertexArrays'); gl('glBindVertexArray', vao); ubo = one('glGenBuffers')
VS = '#version 300 es\nvoid main() { gl_Position = vec4(gl_VertexID==1 ? 3.0 : -1.0, gl_VertexID==2 ? 3.0 : -1.0, 0.0, 1.0); }'
def run(frag, uniforms):
    """uniforms: list of lists of floats, the bytes of the only uniform block for each draw; gives the four numbers of each"""
    p = gl('glCreateProgram'); a, b = shader(0x8B31, VS), shader(0x8B30, frag); gl('glAttachShader', p, a); gl('glAttachShader', p, b); gl('glLinkProgram', p); ok = I(); gl('glGetProgramiv', p, 0x8B82, C.cast(C.byref(ok), V))
    if not ok.value: t = C.create_string_buffer(4000); gl('glGetProgramInfoLog', p, 4000, None, C.cast(t, V)); raise Exception('link '+t.value.decode())
    gl('glUseProgram', p); res = []; k = I(); gl('glGetProgramiv', p, 0x8A36, C.cast(C.byref(k), V)); need = 0
    if k.value: x = I(); gl('glGetActiveUniformBlockiv', p, 0, 0x8A40, C.cast(C.byref(x), V)); need = x.value; gl('glUniformBlockBinding', p, 0, 0)
    for u in uniforms:
        d = struct.pack(f'{len(u)}f', *u).ljust(need, b'\0'); gl('glBindBuffer', 0x8A11, ubo); gl('glBufferData', 0x8A11, len(d), d, 0x88E4); gl('glBindBufferBase', 0x8A11, 0, ubo); gl('glDrawArrays', 4, 0, 3)
        o = (C.c_float*4)(); gl('glReadPixels', 0, 0, 1, 1, 0x1908, 0x1406, C.cast(o, V)); res += list(o)
    e = gl('glGetError')
    gl('glDeleteProgram', p); gl('glDeleteShader', a); gl('glDeleteShader', b)
    if e: raise Exception(f'error {e:x}')
    return res

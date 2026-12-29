# gl: 87 commands of OpenGL 3.3 core are not there, the page says they are

Hi Alex,

`spec/modules/gl.md` says that `gl` has every command of OpenGL ES 2.0–3.2 and "those of OpenGL 3.3 that ES lacks (`gl.clear_depth`, `gl.get_buffer_sub_data`, `gl.polygon_mode`, `gl.query_counter` ...)". The generator takes only the 13 names of `DESKTOP`. I compared `std/gl.c` with gl.xml: of the 344 commands of the 3.3 core profile 87 are missing.

The ones that a renderer may want:

- `glMultiDrawArrays`, `glMultiDrawElements`, `glMultiDrawElementsBaseVertex`
- `glProvokingVertex`, `glPrimitiveRestartIndex`, `glPointSize`, `glLogicOp`, `glClampColor`
- `glGetTexImage`, `glGetCompressedTexImage`, `glMapBuffer`
- `glTexImage2DMultisample`, `glTexImage3DMultisample`, `glFramebufferTexture3D`, the 1D textures
- `glBindFragDataLocation`, `glBindFragDataLocationIndexed`, `glBeginConditionalRender`, `glEndConditionalRender`
- `glPointParameter*`, `glGetQueryObjectiv`, `glVertexAttribP*`

The rest are the forms of `glVertexAttrib*` with doubles, shorts and bytes, nobody will miss them.

Of ES itself the ones with texts of texts or callbacks have no function: `glTransformFeedbackVaryings`, `glGetUniformIndices`, `glCreateShaderProgramv`, `glDebugMessageCallback`, `glGetBufferPointerv`, `glGetPointerv`, `glGetVertexAttribPointerv`. But `gl.loaded("glTransformFeedbackVaryings")` is true, so it looks as if one could call it. Transform feedback cannot be used without that one, although all the other commands for it are there.

What do you want here? If `gl` should have them, the generator can take the core commands of `DESKTOP_VERSIONS` as it takes those of ES, and `transform_feedback_varyings` and `get_uniform_indices` would be two functions by hand like `shader_source`. If the 13 are what you need, one sentence on the page is enough. I can make the first one, just tell me; I did not want to write into a generated file while you work on it.

Apart from that I found nothing wrong: `tests/gl.sh` passes here on Mesa, also logs of shaders, mapped buffers and errors.

Thanks

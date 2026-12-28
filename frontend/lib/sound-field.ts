// A silent, procedural sketch. No microphone, samples or user data.
// Each row wraps once around a rippled tube. Project the tube at a slight
// angle so the moving folds overlap. Sparse particles drift off its surface.
const vertex = `#version 300 es
precision highp float;
uniform float time;
uniform vec2 pointer;
uniform float scale;
uniform float stride;
out vec3 ink;

float random(float n) {
  return fract(sin(mod(n, 11287.0)*78.233)*4375.5453);
}
void main() {
  float id = float(gl_VertexID)*stride;
  float row = floor(id/960.);
  id += floor(random(row)*stride);
  float seed = random(id+3.);
  float grit = random(id*3.+1.);
  float t = time*.32;
  float u = (mod(id,960.) + .6*seed)*.006544985 + .2*t;
  float v = row*.0392699;
  float mist = step(129600.,id);
  v += mist*grit*6.28;
  float dust = pow(random(id*7.+82.), 5.);
  float twist = v + .65*sin(2.*u-t) + .7*t;
  float pulse = sin(3.*u + .85*t + .6*sin(t));
  float tide = sin(2.*u - 1.3*t + .5*pointer.x);
  float swell = .07*pulse + .046*tide;
  float ripple = .015*sin(8.*u - t + 1.9*twist) + .008*cos(14.*u - 3.*twist + t);
  float r = .575 + swell + (.268+.055*tide)*cos(twist) +
            .085*sin(3.*u+2.*twist-t) + ripple;
  r += (grit-.5)*(.007 + mist*(.12+dust*.55));
  float z = .32*sin(twist)+.17*cos(2.*u+twist+t);
  vec2 p = vec2(cos(u),sin(u))*r;
  p.y += .1*sin(u*2.+twist+t);
  p.x += z*(.24 + pointer.x*.27);
  p.y = p.y*.92 + z*(.46 + pointer.y*.32);
  p *= 1.+z*.16;
  float d = distance(p,pointer);
  p += .03*(p-pointer)*exp(-5.*d*d)*sin(17.*d-4.*t);
  p *= .85;
  float edge = 1.-smoothstep(.89,1.,length(p));
  float shine = .55 + .45*sin(3.*u+v*2.-t);
  float light = .53+.83*pow(.5+.5*cos(twist+.22),3.) + .61*shine;
  light *= .7 + .48*smoothstep(-.27,.37,z);
  light *= .65 + .45*seed + .32*pow(random(row),6.);
  float filament = pow(.5+.5*sin(178.*v+3.*cos(u*3.+t)),5.);
  float lum = mix(.46+.46*filament, .18 + dust*.6, mist)*light*edge;
  vec3 turquoise = vec3(.10, .99, .81);
  vec3 ice = vec3(.10,.57,1.);
  vec3 violet = vec3(.54,.31,1.);
  float band = p.x*.47 - p.y*.88 + .18*sin(2.*u+t);
  vec3 col = mix(turquoise,ice,smoothstep(-.46,.14,band));
  col = mix(col,violet,smoothstep(.04,.8,band));
  ink = (col+.15*pow(shine,5.))*lum;
  gl_Position = vec4(p,0.,1.);
  gl_PointSize = max(1.,scale * mix(sqrt(stride)*(2.1+.46*grit),1.+2.75*dust,mist));
}`;

const fragment = `#version 300 es
precision mediump float;
in vec3 ink;
out vec4 pixel;
void main() {
  float power = 1.-smoothstep(.08,.5,length(gl_PointCoord-.5));
  pixel = vec4(ink*power,1.);
}`;

export function soundField(canvas: HTMLCanvasElement) {
  const gl = canvas.getContext("webgl2", { alpha:false, antialias:false, depth:false, powerPreference:"low-power" });
  if (!gl) return;
  const program = gl.createProgram();
  if (!program) return;
  for (const [type, code] of [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]] as const) {
    const shader = gl.createShader(type);
    if (!shader) { gl.deleteProgram(program); return; }
    gl.shaderSource(shader, code);
    gl.compileShader(shader);
    gl.attachShader(program, shader);
    gl.deleteShader(shader);
  }
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    gl.deleteProgram(program);
    return;
  }
  gl.useProgram(program);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE,gl.ONE);
  const clock = gl.getUniformLocation(program, "time");
  const cursor = gl.getUniformLocation(program, "pointer");
  const scale = gl.getUniformLocation(program, "scale");

  const density = gl.getUniformLocation(program, "stride");

  return {
    resize() {
      const size = Math.min(1050, Math.round(canvas.clientWidth * Math.min(2,devicePixelRatio)));
      canvas.width = canvas.height = size;
      gl.viewport(0,0,size,size);
      gl.uniform1f(scale,size/720);
    },
    draw(seconds: number, x: number, y: number, stride: number) {
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform1f(clock,seconds);
      gl.uniform2f(cursor,x,y);
      gl.uniform1f(density,stride);
      gl.drawArrays(gl.POINTS,0,168000/stride);
    },
    dispose() { gl.deleteProgram(program); },
  };
}

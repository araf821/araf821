#version 300 es
precision highp float; precision highp int;
uniform float t;        // 0 to 1 around the loop; everything that moves must arrive back where it started
uniform float scale;    // pixels for each unit of the card, which is 1200 wide
uniform float high;     // picture height in pixels
uniform bool clear;     // a clear night, or one with cloud
uniform float snowfall; // 0 to 1, controlling the weight of the snow in a winter sky
uniform vec3 ground;    // the card's own background, so the picture fades into it
out vec4 o;
const float TAU = 6.2831853;

// Random numbers from whole ones, with integer math so every graphics card agrees.
float h(ivec3 p){
  uvec3 q = uvec3(p) * uvec3(1597334673u, 3812015801u, 2798796415u);
  uint n = (q.x ^ q.y ^ q.z) * 1597334673u; n ^= n >> 15; n *= 2246822519u;
  return float(n ^ (n >> 13)) / 4294967295.; }
float noise(vec3 p){
  ivec3 i = ivec3(floor(p)); vec3 f = fract(p); f = f*f*f*(f*(f*6. - 15.) + 10.);
  float a = mix(mix(h(i), h(i + ivec3(1,0,0)), f.x), mix(h(i + ivec3(0,1,0)), h(i + ivec3(1,1,0)), f.x), f.y);
  float b = mix(mix(h(i + ivec3(0,0,1)), h(i + ivec3(1,0,1)), f.x), mix(h(i + ivec3(0,1,1)), h(i + ivec3(1,1,1)), f.x), f.y);
  return mix(a, b, f.z) - .5; }

vec2 at(vec2 shift){ return (vec2(gl_FragCoord.x, high - gl_FragCoord.y) + shift) / scale; }
// Roll off the brightest parts, go from light to screen values, and add a grain too fine to see so dark skies don't band.
vec3 show(vec3 c, float roll){
  c = c / (1. + max(max(c.r, c.g), c.b) * roll);
  c = mix(12.92 * c, 1.055 * pow(max(c, 1e-5), vec3(1. / 2.4)) - .055, step(.0031308, c));
  return c + (h(ivec3(gl_FragCoord.xy, 1)) - .5) / 255.; }

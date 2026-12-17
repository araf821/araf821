// The holidays: a snowy hillside with three rows of pines in the haze. The card draws its own moon and falling snow on top.
const vec2 MOON = vec2(620., 94.);
const float LIT = 616.;   // moonlight falls around here
const vec2 EDGES[4] = vec2[](vec2(-.25, -.25), vec2(.25, -.25), vec2(-.25, .25), vec2(.25, .25));

float fbm(vec3 p, int n){ float v = 0., a = 1.; for (int i = 0; i < n; i++) { v += a * noise(p); p = p * 2.03 + 7.1; a *= .5; } return v; }
float hill(float x, float k){ return 222. + k * 12. + 20. * noise(vec3(x / 300., k * 9., 3.)) + 5. * noise(vec3(x / 70., k * 5., 8.)); }

float pine(vec2 p, float x, float foot, float tall, float seed){
  float y = (foot - p.y) / tall; if (y < -.05 || y > 1.) return 0.;
  float tier = fract(y * 7. + seed);
  float w = tall * .21 * pow(1. - y, .9) * (.62 + .5 * (1. - tier)) + 1.6 * noise(vec3(p * .45, seed)) * (1. - y);
  return smoothstep(.9, -.9, abs(p.x - x) - w); }
float forest(vec2 p, float k, float gap, float tall, out float rim){
  float v = 0.; rim = 0.; int g = int(floor(p.x / gap));
  for (int i = g - 3; i <= g + 3; i++) {
    float r = h(ivec3(i, int(k), 2)), x = (float(i) + .2 + .6 * r) * gap, ht = tall * (.55 + .75 * h(ivec3(i, int(k), 3)));
    float m = pine(p, x, hill(x, -k) + 8., ht, r * 5.); v = max(v, m);
    rim = max(rim, m * clamp((p.x - x) * sign(LIT - x) / (ht * .16) + .35, 0., 1.) * exp(-max(abs(x - LIT) - 70., 0.) / 120.)); }
  return v; }

vec3 hills(vec2 p){
  float fog = fbm(vec3(p / vec2(260., 120.), 4.), 4);
  vec3 c = mix(ground * .9, vec3(.022, .021, .048), smoothstep(-20., 190., p.y) * (.75 + .6 * fog));
  // Moonlight: from the drawn moon on a clear night, spread through the clouds otherwise.
  vec2 to = (p - MOON) / vec2(1.5, 1.); float halo = 1. / (1. + dot(to, to) / 9000.);
  vec3 moon = clear ? vec3(.80, .74, .62) : vec3(.42, .50, .95);
  c += moon * (clear ? .050 : .030) * halo * halo * (1. + (clear ? .5 : 1.6) * fog) * (.93 + .07 * sin(TAU * t));
  if (clear) {
    vec2 g = floor(p / 12.); float r = h(ivec3(g, 5));
    if (r > .9) { float d = length(p - (g + .2 + .6 * vec2(h(ivec3(g, 6)), h(ivec3(g, 7)))) * 12.);
      c += vec3(1., .93, .82) * exp(-d * d * .7) * pow(h(ivec3(g, 9)), 3.) * .9 * (.65 + .35 * sin(TAU * (t * 2. + r * 40.))) * smoothstep(190., 90., p.y); } }
  // Each row of pines is nearer and darker than the last.
  for (float z = 3.; z >= 1.; z--) {
    float rim, m = forest(p, z, 15. + 9. * (3. - z), 46. + 26. * (3. - z), rim);
    vec3 body = mix(vec3(.004, .005, .010), vec3(.018, .018, .040), z / 3.6) + moon * rim * .016
              + vec3(.42, .55, 1.) * .012 * smoothstep(.1, .5, noise(vec3(p * vec2(.14, .5), z)));
    c = mix(c, body, m * (1. - .12 * z));
    c = mix(c, mix(vec3(.030, .036, .075), vec3(.022, .023, .05), z / 3.), smoothstep(-.8, .8, p.y - hill(p.x, -z) - 4.)); }
  // The snow they stand in, brightest under the moon, with a few glints.
  for (float z = 0.; z <= 1.; z++) {
    float y = hill(p.x, z), slope = hill(p.x + 4., z) - hill(p.x - 4., z);
    vec2 d = (p - vec2(MOON.x, 236.)) / vec2(5.5, 1.2); float pool = 1. / (1. + dot(d, d) / 1500.);
    float grain = 1. + .35 * noise(vec3(p * vec2(.10, .35), 2. + z)) + .25 * noise(vec3(p * .9, 5.));
    vec3 s = vec3(.030, .040, .088) * (1. - .05 * slope * sign(p.x - LIT)) * exp(-(p.y - y) / 70.) + moon * pool * .045 * (1. + .05 * slope * sign(LIT - p.x));
    ivec2 speck = ivec2(floor(p * 1.1));
    float glint = step(.988, h(ivec3(speck, 77))) * pool * (.5 + .5 * sin(TAU * (t * 3. + h(ivec3(speck, 78)))));
    c = mix(c, s * grain + vec3(.7, .8, 1.) * glint * .30, smoothstep(-.7, .7, p.y - y)); }
  return c; }

void main(){ vec3 c = vec3(0); for (int i = 0; i < 4; i++) c += show(hills(at(EDGES[i])), .28) / 4.; o = vec4(c, 1.); }

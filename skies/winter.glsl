// Winter nights: the moon through drifting cloud, or northern lights when it's clear.

// Noise that loops: it fades between two stretches of time so the end meets the start, keeping the contrast steady.
float loopNoise(vec2 p, vec2 drift, float speed, float seed){
  float w = smoothstep(0., 1., t);
  float a = noise(vec3(p - drift * t, t * speed + seed)), b = noise(vec3(p - drift * (t - 1.), (t - 1.) * speed + seed));
  return (a * (1. - w) + b * w) / sqrt((1. - w) * (1. - w) + w * w); }
float fbm(vec2 p, vec2 drift, float speed, float seed, int n){
  const mat2 TURN = mat2(1.6, 1.2, -1.2, 1.6); float v = 0., a = 1.;
  for (int i = 0; i < n; i++) { v += a * loopNoise(p, drift, speed, seed + float(i) * 17.); p = TURN * p; drift = TURN * drift; a *= .5; speed *= 1.35; }
  return v; }

vec3 stars(vec2 p, float amount){
  vec2 g = floor(p / 13.); float r = h(ivec3(g, 5)); if (r <= .9) return vec3(0);
  float d = length(p - (g + .2 + .6 * vec2(h(ivec3(g, 6)), h(ivec3(g, 7)))) * 13.);
  float twinkle = .65 + .35 * sin(TAU * (t * (1. + floor(h(ivec3(g, 8)) * 3.)) + r * 9.));
  return vec3(.8, .9, 1.) * exp(-d * d * .55) * pow(h(ivec3(g, 9)), 3.) * twinkle * amount; }

const vec2 MOON = vec2(640., 92.);
const vec3 CITY = vec3(1., .3372, .0685);
float density(vec2 p){
  vec2 q = p / 190.; q.y *= 1.75;
  q += .35 * vec2(fbm(q * .8 + 4., vec2(.2, 0), .5, 3., 3), fbm(q * .8 + 9., vec2(.2, 0), .5, 8., 3));
  float n = fbm(q, vec2(.55, 0), .55, 0., 6) + .16;
  n -= .42 * (1. - smoothstep(360., 40., p.y)) + .9 * smoothstep(215., 400., p.y);   // thins out before the squares start
  return pow(clamp(n * 1.7, 0., 1.), 1.25); }

vec3 clouds(vec2 p){
  float d = density(p);
  vec2 to = MOON - p; float far = length(to);
  float shade = 0.; for (int i = 1; i <= 9; i++) shade += density(p + normalize(to) * min(float(i) * 11., far));
  float halo = 1. / (1. + pow(far / 120., 2.));
  vec3 cool = vec3(.62, .78, 1.);
  vec3 sky = ground + cool * .05 * halo + stars(p, .8) * smoothstep(360., 60., p.y) * (1. - d);
  float seas = .82 + .5 * noise(vec3(p / 11., 2.));
  sky = mix(sky, vec3(1., .97, .88) * 1.25 * seas, smoothstep(25., 23.5, far));
  sky += cool * .25 * exp(-max(far - 24., 0.) / 16.);
  // Lit from the moon, with a warm breath of city light from below.
  vec3 lit = cool * (exp(-shade * .62) * (.07 + 1.15 * halo) + .9 * halo * halo * exp(-d * 3.)) + vec3(.016, .026, .046);
  lit += CITY * .012 * smoothstep(40., 260., p.y);
  return mix(sky, lit, 1. - exp(-d * 3.4)); }

vec3 aurora(vec2 p){
  vec3 c = ground + stars(p, 1.3) * smoothstep(1100., 100., p.y);
  for (int i = 0; i < 4; i++) {   // four curtains, each with a sharp lower edge and rays fading upward
    float k = float(i), x = p.x / 420. + k * 2.7;
    float bend = fbm(vec2(x, k), vec2(.25, 0), .7, k * 31., 4);
    float edge = 205. - 7. * k + bend * 150.;
    float up = (edge - p.y) / (150. + 60. * noise(vec3(x * 2., k, 1.)));
    float rays = .62 + .55 * loopNoise(vec2(p.x / 13. + bend * 22., k * 5. + up * .4), vec2(1.2, 0), 1.5, k * 7.)
                     + .95 * loopNoise(vec2(p.x / 46. + bend * 10., k), vec2(.8, 0), 1., k);
    float fold = max(.5 + 1.3 * loopNoise(vec2(x * 1.9, k * 3.), vec2(.4, 0), 1., 50. + k), 0.);
    float body = smoothstep(-.12, .10, up) * exp(-max(up, 0.) * 2.1) * max(rays, 0.) * fold;
    vec3 hue = mix(vec3(.10, 1., .45), vec3(.08, .55, .9), smoothstep(.1, .75, up));
    hue = mix(hue, vec3(.55, .18, .85), smoothstep(.6, 1.4, up));
    c += hue * body * .55 * (1. - k * .13) + vec3(.05, .5, .3) * exp(-abs(p.y - edge) / 190.) * .035 * fold; }
  return c; }

void main(){ vec2 p = at(vec2(0)); o = vec4(show(clear ? aurora(p) : clouds(p), .25), 1.); }

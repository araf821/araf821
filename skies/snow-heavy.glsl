// Blowing snow. The gaps between veils catch the light through the cloud deck.
float sweep(vec2 p, vec2 drift, float seed){
  float a = noise(vec3(p - drift * t, seed + t));
  float b = noise(vec3(p - drift * (t - 1.), seed + t - 1.));
  vec2 w = normalize(vec2(1., 0.) + vec2(-1., 1.) * smoothstep(0., 1., t));
  return dot(w, vec2(a, b)); }

float veil(vec2 p){
  vec2 q = vec2(p.x, p.y - .35 * p.x) / vec2(206., 66.);
  vec2 wind = vec2(.35 + .8 * snowfall, .31);
  q.y += .6 * sweep(q * .59, wind * .5, 32.);
  float v = sweep(q, wind, 7.);
  for (int i = 1; i <= 3; i++){
    q *= 2.07; wind *= 2.;
    v += exp2(-float(i)) * sweep(q, wind, float(i * 17)); }
  return smoothstep(-.52, .56, v); }

// Shear the field along the wind. Each layer drops a whole number of rows per loop,
// so the same flake returns on the same path, even while the gusts change speed.
float flurries(vec2 p, float gap, float rows, float lean, float size, int seed){
  float phase = TAU * t;
  float slope = lean * snowfall;
  float gust = sin(phase - p.x * .008 + float(seed)) + .45 * sin(phase * 2. - p.y * .022);
  p.x -= slope * p.y + (4. + 9. * snowfall) * gust;
  vec2 q = p / gap - vec2(0., rows * t);
  ivec3 id = ivec3(floor(q.x), mod(floor(q.y), rows), seed);
  if (h(id) > .78 * snowfall) return 0.;
  vec2 center = .18 + .64 * vec2(h(id + 1), h(id + 2));
  float r = h(id + 3);
  vec2 d = (fract(q) - center) * gap;
  d.x -= .055 * gap * sin(TAU * (2. * t + r));
  d.y *= .92;
  d /= size * (.7 + .5 * r);
  return exp(-dot(d, d)) * (.34 + .66 * r); }

void main(){
  vec2 p = at(vec2(0));
  vec2 q = (p - vec2(548., 62.)) / vec2(181., 110.);
  float light = exp(-dot(q, q));
  float mist = veil(p);
  float air = 1. - smoothstep(88., 308., p.y);
  vec3 sky = vec3(.007, .014, .029) + vec3(.019, .044, .068) * light;
  sky += vec3(.024, .043, .057) * (.46 + 2.4 * light) * mist * snowfall;
  float snow = .046 * flurries(p, 24., 11., .94, 1.15, 5)
             + .140 * flurries(p, 35., 10., .80, 1.5, 17)
             + .26  * flurries(p, 64.,  8., .62, 2.5, 29);
  sky += vec3(.76, .88, 1.) * snow * (.61 + .85 * light + .46 * mist);
  o = vec4(show(ground + sky * air, .23), 1.); }

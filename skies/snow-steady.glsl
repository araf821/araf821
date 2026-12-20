// Lake-effect snow. A break in the cloud over the harbour, with the shore just visible through the snow.
float glow(vec2 p, vec2 radius){
  vec2 d = p / radius;
  return exp(-dot(d, d)); }

// Crossfade two passes of the same bank, each moving east at the same speed.
float bank(vec2 p, float time){
  vec2 q = (p - vec2(46., -6.) * time) / vec2(143., 61.);
  q += .47 * vec2(noise(vec3(q, 14.)), noise(vec3(q, 19.)));
  float v = 0., weight = 1.;
  for (int i = 0; i < 6; i++){
    v += weight * noise(vec3(q, 123. + float(i) * 7. + .34 * time));
    q = mat2(1.6, 1.23, -1.23, 1.6) * q;
    weight *= .51; }
  return v; }

float cloud(vec2 p){
  float u = fract(t);
  float n = mix(bank(p, u), bank(p, u - 1.), smoothstep(0., 1., u));
  return n + .68 - p.y / 216. - .14 * glow(p - vec2(585., 88.), vec2(160., 110.)); }

vec3 harbour(vec2 p){
  vec2 d = p - vec2(592., 233.);
  float haze = glow(d, vec2(268., 38.)) * .016 + glow(d, vec2(98., 19.)) * .040;
  float lights = 0.;
  int cell = int(floor(p.x / 26.));
  for (int i = cell - 1; i <= cell + 1; i++){
    float x = (float(i) + h(ivec3(i, 2, 4))) * 26.;
    vec2 to = vec2(p.x - x, d.y + 5. * h(ivec3(i, 7, 5)));
    float power = pow(h(ivec3(i, 8, 1)), 2.) * glow(vec2(x - 592., 0.), vec2(180., 1.));
    lights += power * (.33 * glow(to, vec2(2.3, 1.6)) + .044 * glow(to, vec2(9., 6.))); }
  return vec3(1., .48, .23) * (haze + lights) * (1.3 - .55 * snowfall); }

vec3 sky(vec2 p){
  vec2 d = p - vec2(583., 82.);
  float halo = glow(d, vec2(194., 91.));
  float depth = cloud(p);
  float rim = max(depth - cloud(p - (d + vec2(5., -4.)) * .22), 0.);
  float cover = smoothstep(-.19, .44, depth);
  vec3 light = vec3(.36, .66, 1.);
  float pool = glow(d, vec2(85., 60.));
  vec3 sky = light * (.012 + .076 * halo + .27 * pool);
  vec3 cloudLight = vec3(.004, .009, .021) + light * (.052 + .39 * halo) * (rim + .13);
  cloudLight += light * pool * .24 * exp(-max(depth, 0.) * 2.8);
  // Snow in the distance catches light in streaks below the cloud.
  vec2 q = vec2((p.x - .22 * p.y) / 34., p.y / 157.);
  float veil = noise(vec3(q, 36.)) + .45 * noise(vec3(q * vec2(3., 2.), 6.));
  float shaft = glow(p - vec2(597., 148.), vec2(166., 66.)) * (.9 + veil);
  return mix(sky, cloudLight, cover) + light * shaft * .036 * snowfall + harbour(p); }

// Fall by an integer number of rows. The same flakes re-enter from above,
// each with its own gentle sway within the moving grid.
float flakes(vec2 p, int seed, float gap, float rows, float size){
  float u = fract(t);
  p.x -= (.065 + .18 * snowfall) * p.y;
  p.x -= 6. * sin(TAU * u + p.y * .012 + float(seed));
  vec2 grid = p / gap - vec2(0., u * rows);
  ivec3 id = ivec3(floor(grid.x), mod(floor(grid.y), rows), seed);
  float r = h(id);
  if (r > .85 * snowfall) return 0.;
  vec2 d = fract(grid) - .5 - .67 * (vec2(h(id + ivec3(0, 0, 1)), h(id + ivec3(0, 0, 2))) - .5);
  float phase = TAU * (2. * u + h(id + ivec3(0, 0, 3)));
  d.x += .069 * sin(phase);
  float near = h(id + ivec3(0, 0, 4));
  return glow(d * gap, size * (.72 + .55 * near) * vec2(1., 1.16))
         * (.32 + .68 * near) * (.83 + .17 * cos(phase)); }

void main(){
  vec2 p = at(vec2(0));
  float snow = .065 * flakes(p, 11, 31., 7., 1.05)
             + .164 * flakes(p, 24, 46., 7., 1.55)
             + .216 * flakes(p, 32, 73., 6., 2.35);
  vec3 c = sky(p) + vec3(.71, .86, 1.) * snow;
  // Keep the clock and metric labels readable even when a large flake passes behind them.
  float captions = glow(vec2(0., p.y - 185.), vec2(1., 29.));
  float clock = glow(p - vec2(931., 57.), vec2(352., 36.));
  c = mix(c, c * inversesqrt(1. + 1024. * c.g * c.g), max(captions, clock));
  o = vec4(show(ground + c * (1. - smoothstep(215., 318., p.y)), .25), 1.); }

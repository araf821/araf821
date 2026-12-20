// A break in the cloud over a light snowfall. The card adds the closest flakes.

// Follow the wind through two overlapping stretches of cloud so the loop keeps moving at the join.
float billows(vec2 p, vec2 wind, float seed){
  const mat2 turn = mat2(1.6, 1.2, -1.2, 1.6);
  vec2 field = vec2(0);
  float weight = 1.;
  for (int i = 0; i < 6; i++) {
    field += weight * vec2(noise(vec3(p - wind * t, seed)), noise(vec3(p - wind * (t - 1.), seed)));
    p = turn * p; wind = turn * wind; seed += 7.; weight *= .54;
  }
  float w = smoothstep(0., 1., t);
  return dot(field, normalize(vec2(1. - w, w)));
}

float cover(vec2 p){
  vec2 q = (p + vec2(50., 28.)) / vec2(160., 82.);
  q.y += .3 * noise(vec3(q * .8, 35.));
  return billows(q, vec2(.39, -.03), 17.) + (79. - p.y) / 105. + .23 * snowfall;
}

vec3 sky(vec2 p){
  vec2 fromLight = p - vec2(591., 69.);
  vec2 r = fromLight / vec2(196., 130.);
  float glow = exp(-dot(r, r));
  float veil = billows(p / vec2(250., 145.) + 3., vec2(.1, -.02), 2.);
  // Silver on the thin undersides, with cold shafts of light through gaps in the bank.
  float d = cover(p);
  float below = cover(p + vec2(.063 * fromLight.x, 18.));
  float rim = exp(-3.5 * max(d, 0.)) * (1. - smoothstep(-.18, .43, below));
  float beam = billows(vec2(fromLight.x / (150. + p.y), 1.3), vec2(.23, 0.), 62.);
  vec3 haze = vec3(.21, .49, 1.) * (.011 + .081 * glow) * (.91 + .9 * veil);
  haze += vec3(.47, .9, 1.) * max(.04 + .153 * beam, 0.) * glow;
  vec3 bank = vec3(.006, .011, .033) + vec3(.41, .74, 1.) * (.026 + .47 * glow) * rim;
  return mix(haze, bank, smoothstep(-.25, .17, d)) + vec3(.22, .46, .86) * glow * .022;
}

// Tilt the fall with the wind, keeping each layer on a loop of whole rows.
float flurry(vec2 p, float size, int rows, int seed){
  p.x -= p.y * (.13 + .13 * snowfall) + .1 * size * sin(TAU * t);
  vec2 grid = p / size - vec2(0., t * float(rows));
  grid.y += h(ivec3(int(floor(grid.x)), 22, seed));
  ivec2 cell = ivec2(floor(grid.x), mod(floor(grid.y), float(rows)));
  float chance = h(ivec3(cell, seed));
  if (chance > .65 * snowfall) return 0.;
  float phase = h(ivec3(cell, seed + 1));
  vec2 center = .2 + .6 * vec2(h(ivec3(cell, seed + 4)), h(ivec3(cell, seed + 2)));
  center.x += .1 * sin(TAU * (2. * t + phase));
  vec2 delta = (fract(grid) - center) * size;
  float radius = size * (.020 + .018 * h(ivec3(cell, seed + 3)));
  return exp(-dot(delta, delta) / (radius * radius));
}

void main(){
  vec2 p = at(vec2(0));
  float snow = .065 * flurry(p, 32., 7, 91) + .16 * flurry(p, 59., 6, 81);
  vec3 light = sky(p) * (1. - smoothstep(40., 261., p.y)) + vec3(.68, .84, 1.) * snow;
  o = vec4(show(ground + light * (1. - smoothstep(188., 320., p.y)), .20), 1.);
}

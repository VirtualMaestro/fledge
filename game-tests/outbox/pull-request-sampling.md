# sampling: disk fills boxes with little height, latin and stratified keep their parts

branch: fix-sampling

Hi Alex,

two things in `packages/sampling`, found with random parameters.

`disk` finds almost nothing in a deep box with little height, for example trees on ground that goes up and down a bit. Places at least 50 apart on 1000 x 1000, for six seeds:

| height | main | here |
|---|---|---|
| 0 (flat) | 254 245 255 259 243 251 | 262 253 256 251 253 255 |
| 1 | 1 1 1 1 1 1 | 254 250 256 256 250 254 |
| 3 | 1 1 2 3 2 1 | 254 250 256 255 250 250 |
| 10 | 9 1 2 6 4 1 | 258 249 260 256 256 260 |
| 30 | 100 172 89 178 161 1 | 276 276 267 273 275 269 |

The same for a narrow flat one, 5000 x 5: 1 to 6 places instead of 67. Each try took a step of up to two radii along every axis, so nearly all of them left the box, and after 30 the place was given up. Now the step is taken inside of the box. That gives the same places as before with the lost tries left out, so they are spread as before, but a seed gives other places than on main.

`latin` promises that each of `count` equal parts of an axis has one point. The division rounds down, and that can put a point just before its part: with 1,000,000 points 102 parts are empty and 102 others have two. `stratified` has the same, 114 of 1,000,000 cells. Such a point now goes to the first number of its part; all others stay as they are.

- 3,000 random boxes: no two places too near, none outside, and no hole of two radii left when `disk` ends by itself (3,633 found on main).
- Two new tests, both fail on main and pass in `run`, `--interpret` and `--release`.

Cheers

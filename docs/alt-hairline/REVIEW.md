# Hairline version: review rounds

A separate agent, the "Hairline master", reviews each round against Hairline's ten rules, its look checklist
(look.md) and engine, and against the site's own rules. The builder fixes what it lists.

## Round 1 (14 findings: 4 high, 5 medium, 5 low)

| # | Finding | Fix |
| --- | --- | --- |
| 1 | High: "·" in read-outs (`file 3 · 0`, `seat 1·2 · 0`) is the banned "dots between words" | Read-outs are `file 3`, `row 1 seat 2`, `seat 2` |
| 2 | High: the About table claims an empty board | Kept the table (Jigyar said on 14 Dec that Productica has a Board, to be shown without names or faces); dropped every "empty" and "0" from it |
| 3 | High: the dial showed clock digits and twelve hour dots, a second idea; the wedge read as a blade | Hour dots and digits removed, read-out says `wedge`, wedge lowered to just above the ring so it reads as the logo's sector |
| 4 | High: the magazine files did not look open or empty | The whole sloping top is now an opening, painted as a hole, with the floor seams and inner wall corners seen through it, clipped to the opening |
| 5 | Medium: stairs read as a bar chart and hinted at a data claim | Even rises, steps joined into one flight, a stringer along the open side, a clearly bigger rise on hover; no claim in the code |
| 6 | Medium: several blue marks at once on a page | A figure's bright mark is ink at rest and turns blue only under the pointer; the title underline on figure hover was removed |
| 7 | Medium: the phone menu kept a shadow | Removed |
| 8 | Medium: containers carried too many lines | Four ribs per side, one door split, one bar per door |
| 9 | Medium: on phones the tools list was very long | Text first, figure plate capped at 300px |
| 10 | Low: towers' floor lines met at the corner like chevrons | They stop short of the corner |
| 11 | Low: the hall floor showed facets | Rounded with 14 steps per corner |
| 12 | Low: coins too tight, no coin features | Wider spacing, a raised rim on each top coin |
| 13 | Low: the read-out was announced on every hover | The corner read-out is hidden from screen readers; the figure's description stays as its label |
| 14 | Low: hall read-out unclear | `row 1 seat 2` |

## Round 2 (9 findings: 1 high, 5 medium, 3 low)

| # | Finding | Fix |
| --- | --- | --- |
| 1 | High: the About table's description said "six chairs", a count the site cannot back | Now "A board table with chairs round it"; no number anywhere in the figure or its label |
| 2 | Medium: a figure turned blue on hover before anything was chosen | The mark turns blue only while a part is chosen (the read-out shows something); hover alone changes nothing |
| 3 | Medium: on the Data page the dataset link underline was blue at rest, a second highlight | Grey underline at rest, blue on hover |
| 4 | Medium: the magazine files' openings had sharp corners and stray ticks at the seams | Openings rounded; seams clipped just inside the opening |
| 5 | Medium: towers and coin stacks read as rankings (a bar chart in 3D) | Towers are a 3×2 block with close heights; coin stacks are scattered on the counter with a narrow range |
| 6 | Low-medium: the dial's ring was thin and the drawing small | Thicker ring, wider wedge, drawn larger |
| 7 | Low: the dial stayed turned when the pointer moved far away | It returns to rest when the pointer leaves or goes out of reach |
| 8 | Low: the navy footer is a fill | Kept on purpose from the live site, written into the plan as the second exception |
| 9 | Low: the tool plates held much empty space | The drawing is drawn 14% larger inside each tool plate |

## Round 3 (8 findings: 1 high, 3 medium, 4 low)

The reviewer confirmed that the round 2 fixes are in the code and screenshots. Two of them were not complete: the dataset fix covered only one kind of link, and the larger tool drawings pushed the coins past the plate's edge.

| # | Finding | Fix |
| --- | --- | --- |
| 1 | High: on Tools, the coin counter ran past the bottom of its plate, and the towers nearly touched it (caused by round 2's larger drawings) | Coins and towers keep their own size; only the containers and stairs are drawn larger |
| 2 | Medium: the stairs were flat at rest (rule 05: rest is composed) | Two steps stand a little proud at rest, with no trend, and the flight returns to that pose |
| 3 | Medium: in the phone menu, "All tools" sat in a box with no side padding | A plain link line, no box |
| 4 | Medium: body links (Excel, CSV, GitHub, "Our work", Support) used a second blue | Ink with a grey underline at rest, the one accent blue on hover |
| 5 | Low: two blue strokes in the menu at once; the phone Menu button kept its hover border after a tap | The current page's underline goes to ink while Tools is open; hover colours only on devices with a mouse |
| 6 | Low: the Support dial was small in its plate and answered weakly | Drawn larger (scale 2.7) with a wider turn |
| 7 | Low: on phones the tool plates were narrower than the other plates | Full width, like the rest |
| 8 | Low: "Five" and "Six" in screen-reader labels, and "six chairs" in a code comment | Removed |

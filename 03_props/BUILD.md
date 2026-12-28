# Prop build specifications
Each named PNG holds a four-view strip. The two full sheets include the uncut renders. Dimensions below are proposed model targets. Work in meters. Color values describe base materials in sRGB.

| File | Build | Animation or continuity |
|---|---|---|
| umbrella.png | 1.06 m open span, 0.84 m long, ten steel ribs, #D92732 red nylon, brass tips #E8A748, walnut J handle #9C4324 | Pivot at the sliding collar. Fit the removable gold thread to the inside of the crook from scene 12. In the GLB the canopy is open. |
| car.png | 3.39 × 1.47 × 1.65 m, mint #ADC9BD, ivory roof #EEE6D5, yellow plate | Right-hand drive, two round front lamps. Parent the rearview plane to the windshield frame. |
| bicycle.png | 1.81 m long, 0.66 m wheels, teal #226C70, tan saddle #AF6338 | Wire front basket and silver rear rack. Use the bike as a foreground occluder only while rolling the camera. |
| randoseru.png | 0.26 × 0.20 × 0.34 m, original oxblood #722B32, revised red #B41C31, ivory stitch #F4DCC5 | Two silver rivets at flap foot, child-scale straps, inner slip pocket for the recorder. |
| intercom.png | 0.115 × 0.036 × 0.16 m, graphite #23252C, brushed metal #B8AB97 | Exterior module has camera and round button. A03 also needs an indoor monitor, shown in K01. Keep the two devices distinct. |
| futon.png | 1 × 2.05 m, ivory cotton #F1DFBF, indigo quilt #1B2D51, gold stars #DFA745 | Anchor edges and deform the central fabric. Inhale 2.1 s, hold 0.32 s, exhale 2.7 s. Freeze on the child's listening beat. |
| cake.png | 0.18 m diameter, whipped cream #FFF3D7, strawberry #DB1A20, gold wax #EDAC3E | Eight real wicks and a separate inverted ninth flame. Generated paintings have unreliable counts. Use the 3D insert as the count reference. Scale the GLB uniformly by 1/6 from its staging units for the 18 cm cake. |
| recorder.png | 0.042 × 0.017 × 0.112 m, silver #ABA99E, red switch #CE202D | Two microphones on top. Animate the button moving down 2 mm. Keep case scratches identical in the age cut. |

The hero and cake GLBs in 06_motion contain static mesh geometry with simple materials. Lighting, rain and ignition live in the renderer scripts. Remaining props are sheet references. Some images flatten the handle hook or vary the basket and buckle details. Preserve the model specification on future shots.

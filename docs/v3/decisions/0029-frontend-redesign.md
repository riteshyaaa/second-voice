# ADR 0029 · Second Voice interface

Implemented for local engineering on 2026-12-27 under [ADR 0017](0017-phase10-accessibility.md). No change to phase acceptance or publication status.

## Scope and decision

Someone visiting for the first time should be able to find offline writing immediately, understand the review step without recording, and start a session. Returning users need predictable access to recording, text, the board, settings and stop controls. The earlier public page separated two demos with seven technical stages and repeated consent explanations.

Keep the particle animation the owner liked. The latest review ruled out the dim background, heavy display lettering and cartoon illustrations. Give the public pages and workspaces a white reading surface, deep navy text and blue controls. Limit larger areas of color to the message being edited, the voice example and the closing invitation to write. Use the existing light treatment for the particle art. The renderer, its timing and its fallback image are unchanged. The account pages use line artwork in place of a portrait.

Use one local variable Latin subset of [Instrument Sans](https://github.com/google/fonts/blob/main/ofl/instrumentsans/OFL.txt) from Google Fonts. Ship the license alongside it. The system stack covers other scripts. Light is the browser default. Retain previously selected dark and system themes, high contrast and text sizing. The offline document follows the stored theme while remaining independent of custom fonts, images and React.

## Navigation and composition

Place Record, Write and Phrase board directly below the opening. Give each destination the same name and symbol in the workspace where feasible. A compact header shows the current section on wide screens. Write offline stays in reach when the menu is closed. The [walkthrough](../preview/message-review.png) lets a visitor review a request for water, try asking for tea or coffee and display the edited text. Restart restores the original. The example stays on the device, requests no microphone and produces no audio. A separate sound console makes the example, suggestion and confirmation visible together. The closing action links directly to the writer.

Wide workspaces give up some line length for a persistent list of tools. The communication screen puts playback alongside input and review. Board users can keep the editor in sight while scanning their phrases. Narrow layouts, enlarged account text and simple communication mode retain a single reading sequence for the composer. Settings separates browser preferences from account and privacy controls. The offline editor and phrase choices use a separate, self-contained layout to preserve the existing cache boundary.

## Symbols and navigation

The earlier illustrated keyboard resembled a calculator at small sizes. Bright, tilted objects beside every heading also competed with the task. Keep page titles typographic. Use a consistent two-tone symbol at each point of action, including the phrase cards. A local subset of [Phosphor Core 2.1.1](https://github.com/phosphor-icons/core) provides the SVG paths in Phosphor.tsx and PhraseSymbols.tsx. The [MIT license](../../../frontend/public/phosphor-LICENSE.txt) ships with the frontend. Only the selected paths are included, with no remote requests or extra runtime package. Preserve the underlying card values and render unrecognized symbols as text.

The waveform wordmark returns home. The public navigation keeps three section destinations, shows location while scrolling and collapses into a single column on phones. The workspace separates the composer and playback settings on wide screens. Settings groups controls by browser, account and privacy. The most visually prominent objects below the hero are the example request, the playback contours and a handwritten greeting that starts and ends in a wave.

## Public header and shortcuts

The public navigation uses an inset navy bar with mint accents to frame the white hero. The bar keeps its inset and dimensions while scrolling. Small screens retain the offline writer alongside the menu trigger. The logo returns home. These decisions follow the earlier Amie and Loom navigation reviews. The white opening, its controls and particle renderer stay in place.

Use the same dot spacing and ink colors for the three shortcuts below the hero. The waveform pulses for Record, the cursor blinks twice for Write and the nine tiles move in sequence for Phrase board. The shapes are original SVG drawings. Phosphor remains in the smaller controls. Text provides each link's name and purpose. At 200% text on narrow screens the links give the full width to the labels. The mint walkthrough and separate white message area distinguish the editable example from the opening. Use a darker teal surface in dark mode and the system of black and white surfaces in high contrast.

The shortcuts reveal on entry where view timelines are supported. Hover, keyboard focus and press trigger finite animations of approximately one second. The pencil moves in a short writing stroke over a stationary line. Remove these effects when reduced motion is selected, including a change during playback. Existing actions stay available without animation.

## Motion

The public illustration is silent. A local WebGL 2 shader draws a deformed ring from elapsed time and pointer position. No microphone input, measurements or network calls are involved. The browser can draw up to 84,000 points, thinning the mesh on sustained slow frames. Limit the backing buffer to 1050 pixels per side. Pause and resume keep the current animation time. Suspend work offscreen and when the tab is hidden. The bundled WebP provides a still frame for reduced motion, unavailable WebGL or lost context.

In the walkthrough, reserve the height of the longest text and the tallest controls at the current width. Hide the inactive content visually and from assistive technology. Keep the word choices stationary and move keyboard focus to the selected word when entering review with the keyboard. A single decorative SVG path draws over 650 ms and changes amplitude over 340 ms. Only the message and explanatory text move on step changes. The illustration represents an example and carries no audio measurements. The separate voice demo meter moves only during playback.

Account artwork responds to field focus and runs no idle loop. Use brief transitions on buttons, dialogs and panels. Honor account and system reduced-motion choices. No interaction requires a gesture or a timed response.

The menu lines rotate into a close mark over 250 ms. Hover, press and keyboard focus trigger a single 460–700 ms gesture on supported icons. The contact area stays fixed. Browsers with view timelines draw the greeting on entry. A writer link hover or keyboard focus replays the stroke. The demo's contours rotate and the decorative bars move during playback only. Reduced motion preserves the symbols and removes the animations. Keep the offline writer self-contained and honor the system motion preference there.

## Review and data boundaries

Combine all four public samples in one language selector. Label examples as fixed, show the suggested words, require the checkbox, cancel playback on selection changes and reject a response that differs from the visible wording. No request for microphone permission on the overview. Keep the existing signed-in server confirmation path, account preferences, retention and offline cache policy. The guide describes board selection and confirmation separately.

## Reference notes

The first five sources informed information design through public page text. For the navigation revision, a separate local Chromium session captured the next four public sites and hovered a navigation link on each. Timings below come from the links’ computed styles. The Awwwards gallery timed out.

| Page | Useful pattern | Limit and adaptation |
| --- | --- | --- |
| [Voiceitt home](https://www.voiceitt.com/) | Describes the intended speaker early | Keep one communication journey separate from enterprise uses. |
| [AssistiveWare home](https://www.assistiveware.com/) | Opens around the person using AAC | A large product catalog would distract here. Lead with the speaker's choice of input. |
| [Smartbox navigation](https://smartboxaac.com/ukie/) | Distinguishes trying a product from support | Keep the demo and offline writer visible without a multilevel catalog. |
| [Speechify home](https://speechify.com/) | Leads with a concrete task | Avoid universal promises. Name the three input choices. |
| [ElevenLabs home](https://elevenlabs.io/) | Puts playback close to its example | Use a single review surface with clear limits instead of multiple generator categories. |
| [Linear](https://linear.app/) | Restrained navigation above a product view. The Customers link defines a 100 ms color transition. | Keep current-location feedback visible after hover ends. |
| [Raycast](https://www.raycast.com/) | Inset header with a distinct top edge. The Pro link defines a 200 ms transition. | Adapt the spacing to retain a permanent writing shortcut on phones. |
| [Teenage Engineering OP–1](https://teenage.engineering/products/op-1) | Close view of physical keys and speaker grille | Use tactile language buttons with a check and pressed state. |
| [Ableton Live](https://www.ableton.com/en/live/) | An abrupt change of color and type separates major sections. | Use one contrasting background around the demo and keep the examples on the reading surface. |

For the latest revision, a separate browser session followed links from [Recent](https://recent.design/websites). On [Amie](https://amie.so/) the Pricing link gained a faint background over 150 ms and the navigation stayed accessible while scrolling. [Interfere](https://interfere.com/) placed an explanation opposite a heading before its product demonstration. [Paste](https://pasteapp.io/) exposed more choices on hover. Adopt the split heading, direct demonstration and compact header. Keep every control operable by touch and keyboard. [Typewolf](https://www.typewolf.com/) informed the spacing review.

For the symbol revision, Chromium navigation and scroll checks covered [Recent](https://recent.design/websites), [Animated Icons](https://animatedicons.co/), [Lucide](https://lucide.dev/icons/), [Loom](https://www.loom.com/), Amie and Paste. Recent changed its Design link from gray to black on hover over 120 ms. Animated Icons changed the All Icons link to blue over 150 ms. Lucide's gallery made stroke consistency easy to compare. Loom's playback control remained prominent against its media. Use short, reversible hover feedback and keep names visible. Avoid a dense icon gallery or a second navigation bar on the overview.

## Local verification

[Desktop](../preview/overview-desktop.png) and [mobile](../preview/overview-mobile.png) captures show the public page. Chromium inspection found a moving menu trigger, uneven language wrapping and a two-line action at 320 px. An in-flow disclosure, paired language controls and narrow button spacing resolved these. In the motion revision, the original fixed-density renderer was slow in headless Chromium. Adaptive density reduces the workload. Frame timing still varies by device. A browser check compared captured frames while paused and after resume, then verified the reduced-motion fallback. Additional checks covered switching walkthrough steps and reflow up to 200% text.

[Registration](../preview/account-desktop.png), [desktop workspace](../preview/workspace-desktop.png), [mobile workspace](../preview/workspace-mobile.png), [board](../preview/board-desktop.png) and [offline writing](../preview/write-desktop.png) show empty fields or built-in content. The captures use local development servers and a disposable account. Inspecting the moving account artwork exposed both horizontal overflow at tablet sizes and an off-center pivot. Rotating the inner SVG group about its own bounds resolved both. A separate narrow layout removes the artwork when account text is enlarged. The regression suite also switches password visibility and checks the current header destination after navigation.

The previous walkthrough changed height by 27 px at the narrowest width. The new example held its height through all steps at 320, 360, 390, 768, 1024, 1440 and 1920 px without horizontal overflow. Rapid automated clicks while choices moved could scroll the example under the header. After limiting the animation to text, five consecutive cycles at 1440 px retained the same scroll offset with motion enabled. Keyboard users enter review on the selected option. The browser suite checks edits, reset, keyboard focus, section height and scrolling.

The symbol pass included desktop and mobile captures, seven widths on the overview and eight signed-in routes with disposable data. The sample edit held its height at every tested width. A browser speech stub exercised contour and bar motion during playback, immediate suppression on reduced motion and the stopped state. The browser regression toggles motion while hovering each shortcut. Checks of the signed-in public menu covered 320 to 1440 px. At 320 to 1920 px the public header stayed on one row with standard text. The hero markup and its layout rules matched the versions captured before the header work. Impeccable flagged Instrument Sans and an accent on the confirmed output panel. Retain the approved hero type and the visual distinction alongside the explicit confirmation label.

The production build, TypeScript, 58 unit tests and all five isolated browser suites passed. Public checks cover touch, Escape focus return, exact server wording, confirmation reset and widths 320, 360, 390, 768, 1024, 1440 and 1920. A separate local speech spy received the four matching phrases and stops. A simulated response mismatch produced no utterance. Authenticated checks include keyboard, reflow, large text, high contrast, reduced motion, review, speech locking and offline recovery. The 18 Phase 10 axe scans reported no violations. Some contrast results were incomplete. No physical-device, listening, screen-reader or participant validation. No accessibility conformance or AI effectiveness claim.

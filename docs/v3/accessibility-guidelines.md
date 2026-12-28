# Accessible communication design

See [ADR 0029](decisions/0029-frontend-redesign.md) for the shared palette, overview, sample review behavior and responsive checks. Keep Write offline reachable with the menu closed. When closing the menu with Escape, return focus to its trigger.

For the public header, reserve scroll space above destinations and expose the current location in the link list. At enlarged account text sizes, move the navigation out of the side column. Keep the offline writer, board editor, and language choices usable in a single column. Ensure both password visibility states have a keyboard-accessible toggle.

The public header must keep the focused link visible while scrolling. Preserve the order of the Record, Write and Phrase board links when the layout changes. Keep visible labels alongside animated shortcuts. The symbols on phrase cards supplement the original words. Preserve custom symbols and expose the favorite state to assistive technology. Verify that switching to reduced motion stops decorative movement during demo playback without interrupting playback.

Keep every control stationary as the visitor moves through the sample edit. Reserve space for the longest choice at the current font size. Keyboard activation of Review words should put focus on the chosen word. Check quick successive clicks with motion enabled and repeat the flow with reduced motion.

Keep decorative motion out of the message review process. Run the decorative particle animation only while the hero is visible. Show a still image when reduced motion is enabled in the browser or in Settings. Preserve the original words and all actions when transitions are disabled.

Use [WCAG 2.2](https://www.w3.org/TR/WCAG22/) Level AA as an engineering target and the [WAI dialog pattern](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/) for modal behavior. No conformance declaration.

- Start with one descriptive h1, main landmark and skip link. Keep DOM reading and focus order aligned. Use real links, buttons, form labels, fieldsets and details. Native dialogs need a name, close button, Escape, focus containment and return to the opener. Check 1.3.1, 2.1.1–2, 2.4.1–3, 2.4.6–7, 2.4.11 and 4.1.2.
- Use the Tailwind semantic palette in globals.css. Use primary for actions, error plus words for errors, and a visible check plus pressed state for selection. Confirm 4.5 to 1 normal text, 3 to 1 large text and meaningful component edges. Test focus against the adjacent surface in every theme. Review opacity, forced colors and states individually. Check 1.4.1, 1.4.3 and 1.4.11.
- Use rem text and line height with space for vowel marks. Render preserved text as escaped text with whitespace intact. Set language when known. Mixed text is never proof of language. Keep spelling previews separate. Test input composition, 200% text, 320 CSS pixel reflow and portrait/landscape. Check 1.3.4, 1.4.4, 1.4.10, 1.4.12 and 3.1.1–2.
- Use shell, panel, stack, columns, actions, action, notice and message styles. Default primary controls are at least 48 CSS pixels high with a 64 pixel option. Keep native checks inside large labels. The product target exceeds the 24 CSS pixel AA minimum subject to WCAG exceptions. Allow clicks, keyboard and single taps. Never require drag, hold or silence detection. Check 2.2.1, 2.5.1–3 and 2.5.7–8.
- Keep final evidence, proposal, risk flags, choice, edited wording and exact confirmation distinct. Keep the provisional feed outside live regions. Announce transitions, failures and recovery without reading elapsed ticks. No automatic speech. Keep controls for cancellation near pending work. Check 3.2.1–2, 3.3.1–3 and 4.1.3.
- Test new or changed states with authenticated browser automation and [owner verification](phase10-manual.md). Track incomplete results separately. Keep assistive technology, switch access, target-user and physical-device findings separate from automation.

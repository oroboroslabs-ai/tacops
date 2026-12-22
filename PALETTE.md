# Civic Glass — platform palette

Not the usual cyan-on-black. This is a civic palette: **warm ink, brass light, verdigris data, coral
for dissent.** It reads like a public building at night rather than a startup dashboard, which is the
point — the platform is a commons, not a product.

## Tokens

| Token | Hex | Use | Contrast on ink |
|---|---|---|---|
| Ink 0 | `#070A0C` | page base | — |
| Ink 1 | `#0B1114` | panel base | — |
| Ink 2 | `#111A1E` | raised surfaces | — |
| Bone | `#F4EFE6` | primary text | **17.33:1** |
| Dim | `#9AA6A3` | secondary text, metadata | **7.57:1** |
| Brass | `#E3B04B` | action, focus, primary button | ink-on-brass **9.50:1** |
| Brass light | `#F7D488` | hover, specular, active nav | ink-on-brass **13.23:1** |
| Brass deep | `#D9A441` | gradient end, pressed | — |
| Verdigris | `#6FE0B8` | verified chains, links, joins | **11.80:1** |
| Verdigris deep | `#3F9C81` | secondary accent, borders | — |
| Coral | `#EF8A70` | forks, errors, broken chains | **7.73:1** |
| Brass text | `#E8C07A` | rule-change tags | **11.09:1** |
| Aurora warm | `#2A2317` | background glow, top | — |
| Aurora green | `#14231F` | background glow, right | — |
| Aurora indigo | `#1B2340` | background glow, bottom | — |

## Rules
1. **Brass is action only.** Buttons, focus rings, the active tab. Never body text.
2. **Verdigris means trust.** Verified chains, links, successful joins. If it's green, it's checked.
3. **Coral is dissent.** Forks, refusals, broken chains. It should feel like a signal, not an alarm.
4. **Glass stays neutral.** Whites at 4–9% opacity; the colour comes from light behind it.
5. **No pure black, no pure white.** Ink 0 and bone, always slightly warm.

## Contrast
Every text pair above passes WCAG AA; the primary text and buttons pass AAA. Measured with the
standard relative-luminance formula, not estimated.

## Where it lives
`client/index.html` and `client/p2p.html` — CSS custom properties at the top of the file. Change the
tokens there and the whole surface follows.

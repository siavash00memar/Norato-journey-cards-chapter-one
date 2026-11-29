# Journey guide icon assets

Generated with the built-in imagegen tool. The transparent originals remain in the Codex generated-images directory. Web exports are 160 × 160 transparent PNGs in `site/assets/journey/icons/`, displayed at 20–44 CSS pixels. Only resampling was applied to the generated originals.

## Shared generation prompt

Use case: stylized-concept. Create one premium soft 3D clay UI icon for a Persian educational guidance website. Transparent background, no text, no letters, no border, no tile, no extra floating sparkles. Matte porcelain and soft rubber, rounded generous bevels, coherent compact silhouette, gentle top-left studio lighting, subtle ambient occlusion, restrained specular highlight. Royal blue #356AE6, warm yellow #FDC101, ivory highlights. Three-quarter front view, almost frontal for legibility at 32 pixels, centered with 12% padding, orthographic, square canvas. Subject:

Each subject below was appended to the shared prompt in a separate generation call:

| File | Subject |
| --- | --- |
| `route.png` | a small winding blue route with two ivory waypoints and one yellow destination flag. Very simple readable path. |
| `target.png` | a thick rounded blue and ivory bullseye with a single yellow arrow hitting the center. Clear target icon. |
| `result.png` | a rounded ivory report card with two simple blue horizontal indented lines and a large yellow checkmark badge at lower right. No text. |
| `counselor.png` | two overlapping rounded chat bubbles, front royal blue with three ivory rounded dots, rear warm yellow. Clearly a conversation, no faces. |

The same four assets are reused in section headings and navigation. They are decorative (`alt=""`); visible Persian labels carry the meaning. The touch instruction uses a lightweight inline vector hand icon, independent of the decorative set.

## Distinct step-output icon

`site/assets/journey/icons/output.png` replaces the checkmark report only for **خروجی قدم**, in both the web guide and A5 card. **دستاورد مورد انتظار** retains `result.png`; the navigation's group label retains that achievement icon.

Generated separately with the built-in imagegen tool and exported as a transparent 160 × 160 PNG. Prompt:

Use case: stylized-concept. One soft 3D clay UI icon representing a student's INITIAL EDUCATIONAL IDENTITY TEST RESULT, for the OUTPUT OF A STEP. Subject: an ivory rounded rectangular score sheet with a thick royal blue rounded top binding, three simple royal blue horizontal bar-chart bars of different lengths, and a small warm yellow circular profile avatar medallion overlapping the lower right corner. The avatar is a simple head and shoulders relief, no facial details. NO checkmark, NO tick, NO star, NO trophy: must look distinct from an achievement checkmark report icon. Colors royal blue #356AE6, warm yellow #FDC101, warm ivory. Matte porcelain and soft rubber, generous rounded bevels, subtle top-left studio light, soft ambient occlusion, compact coherent silhouette, nearly frontal orthographic three-quarter view, minimal detail to remain legible at 24px. Centered square image, 12% transparent padding, genuinely transparent background. No words, no letters, no numbers, no border, no tile, no decorative floating objects.

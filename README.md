# Floss Matcher

Find the closest match for any embroidery thread, keep track of the threads you own, and work out which ones you already have for a pattern.

Floss Matcher is free, works without an internet connection, and keeps your list of threads on your own computer.

## Download

Get the latest version from the **[Releases page](https://github.com/hevansDev/floss-matcher/releases/latest)**.

**Windows**
1. Download the file ending in `-windows.zip`.
2. Right-click it and choose **Extract All**.
3. Open the new folder and double-click **Floss Matcher.exe**. Keep the folder together.
4. If Windows says it "protected your PC", choose **More info**, then **Run anyway**. This happens because the app isn't signed with a paid certificate.

**Mac**
1. Download the file ending in `-macOS.dmg` and open it.
2. Drag **Floss Matcher** into your Applications folder.
3. The first time, right-click the app and choose **Open**, then **Open** again. This is because the app isn't signed with a paid Apple certificate.

## Know where every thread is

Most stash apps tell you what you own. Floss Matcher also tells you **where it is**, so you stop hunting through boxes.

Tell the app how many bobbin boxes you have and how each one is divided (for example, 6 compartments across and 3 down), and it works out a place for every thread. It keeps each colour family together, puts Anchor, Cosmo and Madeira shades beside their DMC equivalents, and can leave room in every compartment for threads you buy later. You see a picture of each box before you commit, and one tap sets the location of every thread, after asking you to confirm. Made a mistake? **Undo** puts everything back.

<table>
<tr>
<td align="center" width="33%"><img src="docs/screenshots/organise-settings.png" alt="Box settings: number of boxes, compartments across and down, bobbins each, spare space and a Suggest a box layout button" width="240"><br><sub>Describe your boxes</sub></td>
<td align="center" width="33%"><img src="docs/screenshots/organise-boxes.png" alt="A picture of a bobbin box, each compartment showing coloured stripes for its threads, with one thread named underneath" width="240"><br><sub>See your box before you fill it</sub></td>
<td align="center" width="33%"><img src="docs/screenshots/stash-locations.png" alt="The stash list grouped by box and compartment, each thread showing its exact place such as Box 1, A1, number 1" width="240"><br><sub>Every thread has a place</sub></td>
</tr>
</table>

Once your threads have places, the **Palettes** screen lists what to pull from your boxes in box order, so you can gather a whole project in one walk along the shelf.

## Every screen

<table>
<tr>
<td align="center" width="33%"><img src="docs/screenshots/match.png" alt="Search screen: DMC 321 with the closest shades from all four brands, each shown as a pair of swatches with a word such as Near match" width="240"><br><b>Search</b><br><sub>Closest shades across DMC, Anchor, Cosmo and Madeira</sub></td>
<td align="center" width="33%"><img src="docs/screenshots/stash.png" alt="My stash screen with fields to add threads, a box settings menu, search, sorting and a list of threads with skein counts" width="240"><br><b>My stash</b><br><sub>Skein counts, search, sorting, CSV import and export</sub></td>
<td align="center" width="33%"><img src="docs/screenshots/pattern.png" alt="Palettes screen: 5 exact, 2 close and 3 no close match, a pull list in box order and flagged threads with the nearest thread you own" width="240"><br><b>Palettes</b><br><sub>What you have, what will do, and what to buy</sub></td>
</tr>
<tr>
<td align="center" width="33%"><img src="docs/screenshots/compare.png" alt="Compare screen: several colours ranked from closest to furthest against DMC 321" width="240"><br><b>Compare</b><br><sub>Rank several colours against one target</sub></td>
<td align="center" width="33%"><img src="docs/screenshots/sources.png" alt="About screen crediting the colour data and tools used" width="240"><br><b>About</b><br><sub>Where every colour comes from</sub></td>
<td></td>
</tr>
</table>

<sub>Screenshots use a made-up demo stash, not anyone's real collection.</sub>

## What it does

- **Search:** pick a DMC, Anchor, Cosmo or Madeira thread, or type a hex colour, and see the closest shades from all four brands, nearest first. Two swatches sit side by side, your target on the left and the match on the right, with a plain word such as "Near match" or "Different".
- **My stash:** record the threads you own and how many skeins of each. Typing a code you already have adds another skein. Sort by date added, colour, number, brand, name, number of skeins or where it is stored. Export your stash as a CSV file, or import one.
- **Boxes:** tell the app how many bobbin boxes you have and how they are divided. It suggests where each thread should go, shows a picture of each box, and can fill in every thread's location after asking you to confirm.
- **Patterns:** add a chart from a PDF and follow it on screen: mark off stitches, pick a thread to light up its squares, and see how many are left. From a pattern you can open its palette and choose substitutes from your stash, which the pattern then uses. Charts drawn with text symbols get their grid automatically; for others you set the grid by hand. Scanned charts have no thread key to read.
- **Palettes:** lists of threads, made by hand or automatically when you add a pattern, each shown as a strip of colour. Check one against your stash to see what you own, what will do instead and what to buy.
- **Compare:** type several colours at once, such as `#b02040, dmc 321, anchor 19`, and see which is closest to your target.
- **About:** links to the project on GitHub and to support it on Ko-fi, the Light, Dark or same-as-your-device setting, an option to show the technical ΔE scores, then where every colour comes from and the licence.

Tap the **?** buttons for short explanations.

## Good to know

- **Colours on screen are only a guide.** Screens differ, and dye lots vary. Hold the real skeins together before you buy or substitute.
- **Anchor, Cosmo and Madeira shades are from published data, not measured by us.** Thread numbers that aren't in the data can't be looked up, but you can still compare them by typing their hex colour.
- **Your stash is saved automatically** on your computer. Use **Export** on the My stash tab now and then for a backup copy.
- **Nothing is uploaded.** The app has no accounts and sends no data anywhere.

## Support

Floss Matcher is free with no adverts. If it saves you time, you can [leave a tip on Ko-fi](https://ko-fi.com/hughevans). It is optional and unlocks nothing.

## Licence and credits

Floss Matcher is free software, released under the **GNU General Public License, version 3** (GPL-3.0). You can use it, share it and change it, and anyone you pass it on to gets the same rights. See [LICENSE](LICENSE).

Some bundled colour data and tools have their own licences, and two data sources have no declared licence. [NOTICE.md](NOTICE.md) and the **About** tab in the app list every one and credit its author. Floss Matcher is not affiliated with DMC, Anchor, Cosmo or Madeira, and those names belong to their owners.

Want to help or build it yourself? See [CONTRIBUTING.md](CONTRIBUTING.md).

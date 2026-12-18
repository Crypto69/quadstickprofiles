# Game lists

Each file here says what every controller button does in one game, mode by mode
("On foot", "Driving", "Flying"…). QuadStick Profile Studio ships them all: on the
editor's controller tab, type a game's name and each button shows what it does in
that game. One click makes a QuadStick mode for every game mode, and a sip or puff
on the side tube moves between them.

You can add a game, or fix one, by sending a file in. You don't need to know any code.

## The format

One Markdown file per game and console:

```markdown
# Grand Theft Auto VI
Platform: PlayStation

## On foot

| Button | Input | Action |
|---|---|---|
| Left Stick | Move | Move |
| L1 | Press | Holster weapon |
| L1 | Hold | Weapon wheel |
| L3 | Double press | Sprint |

## Vehicle

| Button | Input | Action |
|---|---|---|
| R2 | Press | Accelerate |
| L2 | Press | Brake / reverse |
```

- **The first line** is `#` and the game's full name, the way the box says it. People
  find it by typing "gta 6" or "cod" anyway.
- **The platform** goes on a `Platform: PlayStation` or `Platform: Xbox` line. A title
  like `# Valorant: PlayStation 5 Controller Commands` works too.
- **Each game mode** is a `##` heading with a table under it. The table needs the
  columns `Button` and `Action`; `Input` is optional. Keep those words in English.
- **Mode names** become QuadStick mode names, so use plain English letters and no
  commas. "1." in front and "controls" at the end are dropped.
- **Buttons:** use PlayStation names (Cross, Circle, Square, Triangle, L1–R3, Touchpad,
  Options, Create) or Xbox names (A, B, X, Y, LB, RB, LT, RT, LS, RS, View, Menu,
  Share), matching the platform line. Both kinds also take D-Pad Up/Down/Left/Right
  and Left Stick / Right Stick.
- **Input:** "Press", "Move" or blank is the plain action. Anything else ("Hold",
  "Double press") is added to the label: `Crouch (hold: Rest)`.
- **Two buttons for one action:** `L1 / R1` or `L1 or R1` puts the action on both.
- **What gets left out:** combos like `L1 + R1`, and sentences in the Button column.
  They can't sit on one button. The file still imports; the app lists what it left out.
- **Anything else** in the file is ignored: notes, sources, a summary table. Please
  keep a `Source:` line saying where the controls came from.

## File names and consoles

Name the file after the game and console, with underscores:
`Elden_Ring_PS5_Controls.md`, `Elden_Ring_Xbox_Controls.md`.

The app adds the console to the name, "Game (PS5)" or "Game (Xbox)", so the two
sit side by side. Don't write it in the heading yourself.

Send both when you can: games don't always put a job on the same button (GTA 6 opens
the map with the Touchpad on PlayStation but with View on Xbox).

## Check your file before you send it

Easiest: in the app, open any profile, go to the controller tab, and click
**Import a game list**. It says what is wrong, or which rows it left out.

From a checkout of this repository:

```
pytest -q tests/test_game_lists.py
```

## Send it in

- **Pull request:** add or change the file in this folder and open a pull request.
  The checks run the test above on every file here.
- **No GitHub account handy?** Open an issue and attach the file.

Please say in the pull request or issue whether you checked the controls in the game
itself, or copied them from a guide. Most lists here come from published guides and
have not been tested in the game yet.

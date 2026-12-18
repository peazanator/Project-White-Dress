# Word Guess

A small Wordle-style game written in plain HTML, CSS and JavaScript, as a project for learning app logic and interactivity. It needs no installs and no build step.

## How to play

Guess the hidden 5-letter word in 6 tries. After each guess, the tiles change colour:

- 🟩 **Green**: the right letter in the right spot
- 🟨 **Yellow**: the letter is in the word, but in a different spot
- ⬜ **Grey**: the letter isn't in the word

Type on your keyboard or tap the on-screen keys. Press **Enter** to submit a guess.

## Running it

Open `index.html` in a web browser. That's all.

To put it online for free, turn on **GitHub Pages** in the repo's settings (Settings → Pages → deploy from a branch).

## How the code is organised

| File | What it does |
| --- | --- |
| `index.html` | The page structure: header, board, message and keyboard |
| `style.css` | Colours, layout and animations (including dark mode) |
| `words.js` | The list of possible answers |
| `game.js` | All the game logic, with comments |

`game.js` follows one simple pattern that most apps use:

1. **State**: one object holds everything about the current game (`answer`, `guesses`, `current`, `gameOver`).
2. **Input**: key presses change the state (`handleKey`).
3. **Render**: after every change, `render()` redraws the screen from the state.

The most interesting function is `scoreGuess`. It handles repeated letters correctly (for example, guessing `PAPER` when the answer is `APPLE`) by counting letters before it marks anything yellow.

## Ideas to try next

These are roughly in order of difficulty:

1. Add more words to `words.js`.
2. Change the colours in `style.css`.
3. Show a win streak or stats, saved with `localStorage`.
4. Reject guesses that aren't real words, using a bigger list of valid words.
5. Add a "daily word", so everyone gets the same puzzle each day. (Hint: base the choice on the date instead of `Math.random()`.)
6. Add a hard mode, where you must reuse any letters you've already found.
7. Flip the tiles one by one when a guess is revealed.


## Screenshot Tool

The `screenshot-tool/` folder holds a tool that takes full-page screenshots of every URL in a spreadsheet. Start with [screenshot-tool/How to use this.md](screenshot-tool/How%20to%20use%20this.md).

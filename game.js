// ============================================================
// Word Guess: a Wordle-style game.
//
// How the code is organised:
//   1. Settings
//   2. Game state   (the data that describes the game right now)
//   3. Game logic   (pure functions: data in, data out, no DOM)
//   4. Drawing      (turning the state into things on screen)
//   5. Input        (keyboard and clicks that change the state)
// ============================================================

// ---------- 1. Settings ----------

const WORD_LENGTH = 5;
const MAX_GUESSES = 6;

const KEYBOARD_ROWS = [
  ["q", "w", "e", "r", "t", "y", "u", "i", "o", "p"],
  ["a", "s", "d", "f", "g", "h", "j", "k", "l"],
  ["enter", "z", "x", "c", "v", "b", "n", "m", "back"],
];

// ---------- 2. Game state ----------

// Everything the game needs to remember lives in this one object.
// When something happens, we change the state and then redraw.
let state;

function newState() {
  return {
    answer: WORDS[Math.floor(Math.random() * WORDS.length)],
    guesses: [],      // finished guesses, e.g. ["crane", "shine"]
    current: "",      // letters typed so far in the current row
    gameOver: false,
  };
}

// ---------- 3. Game logic ----------

// Compare a guess to the answer and give each letter a result:
//   "correct": right letter, right spot (green)
//   "present": letter is in the word, but somewhere else (yellow)
//   "absent":  letter isn't in the word, or all copies are used up (grey)
//
// The tricky part is repeated letters. If the answer is "apple" and
// you guess "paper", only as many letters can be yellow or green as
// the answer actually has. That's why we count the letters first.
function scoreGuess(guess, answer) {
  const result = new Array(WORD_LENGTH).fill("absent");
  const remaining = {}; // answer letters not yet matched, with counts

  // Pass 1: mark exact matches green, and count the leftover letters.
  for (let i = 0; i < WORD_LENGTH; i++) {
    if (guess[i] === answer[i]) {
      result[i] = "correct";
    } else {
      remaining[answer[i]] = (remaining[answer[i]] || 0) + 1;
    }
  }

  // Pass 2: mark letters yellow while there are leftovers to use up.
  for (let i = 0; i < WORD_LENGTH; i++) {
    if (result[i] === "correct") continue;
    const letter = guess[i];
    if (remaining[letter] > 0) {
      result[i] = "present";
      remaining[letter]--;
    }
  }

  return result;
}

// Work out the best colour for each key on the keyboard.
// Green beats yellow, and yellow beats grey.
function keyColors(guesses, answer) {
  const rank = { absent: 1, present: 2, correct: 3 };
  const colors = {};
  for (const guess of guesses) {
    const score = scoreGuess(guess, answer);
    for (let i = 0; i < WORD_LENGTH; i++) {
      const letter = guess[i];
      const old = colors[letter];
      if (!old || rank[score[i]] > rank[old]) {
        colors[letter] = score[i];
      }
    }
  }
  return colors;
}

// ---------- 4. Drawing ----------

const boardEl = document.getElementById("board");
const keyboardEl = document.getElementById("keyboard");
const messageEl = document.getElementById("message");

// Build the empty grid of tiles once.
function buildBoard() {
  boardEl.innerHTML = "";
  for (let r = 0; r < MAX_GUESSES; r++) {
    const row = document.createElement("div");
    row.className = "row";
    for (let c = 0; c < WORD_LENGTH; c++) {
      const tile = document.createElement("div");
      tile.className = "tile";
      row.appendChild(tile);
    }
    boardEl.appendChild(row);
  }
}

// Build the on-screen keyboard once.
function buildKeyboard() {
  keyboardEl.innerHTML = "";
  for (const keys of KEYBOARD_ROWS) {
    const row = document.createElement("div");
    row.className = "key-row";
    for (const key of keys) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "key";
      button.dataset.key = key;
      if (key === "enter" || key === "back") {
        button.classList.add("wide");
        button.textContent = key === "back" ? "⌫" : "Enter";
        button.setAttribute("aria-label", key === "back" ? "Backspace" : "Enter");
      } else {
        button.textContent = key;
      }
      row.appendChild(button);
    }
    keyboardEl.appendChild(row);
  }
}

// Make the screen match the current state.
function render() {
  const rows = boardEl.children;

  for (let r = 0; r < MAX_GUESSES; r++) {
    const tiles = rows[r].children;

    // Which word belongs in this row, and has it been scored yet?
    let word = "";
    let score = null;
    if (r < state.guesses.length) {
      word = state.guesses[r];
      score = scoreGuess(word, state.answer);
    } else if (r === state.guesses.length) {
      word = state.current;
    }

    for (let c = 0; c < WORD_LENGTH; c++) {
      const tile = tiles[c];
      const letter = word[c] || "";
      tile.textContent = letter;
      tile.className = "tile";
      if (letter) tile.classList.add("filled");
      if (score) tile.classList.add(score[c]);
    }
  }

  const colors = keyColors(state.guesses, state.answer);
  for (const button of keyboardEl.querySelectorAll(".key")) {
    button.classList.remove("correct", "present", "absent");
    const color = colors[button.dataset.key];
    if (color) button.classList.add(color);
  }
}

let messageTimer;

// Show a message. If `stay` is false, it fades away after a moment.
function showMessage(text, stay = false) {
  messageEl.textContent = text;
  clearTimeout(messageTimer);
  if (!stay) {
    messageTimer = setTimeout(() => (messageEl.textContent = ""), 1500);
  }
}

// Wiggle the current row to show a guess was rejected.
function shakeRow() {
  const row = boardEl.children[state.guesses.length];
  row.classList.remove("shake");
  void row.offsetWidth; // trick: restarts the CSS animation
  row.classList.add("shake");
}

// ---------- 5. Input ----------

function addLetter(letter) {
  if (state.current.length < WORD_LENGTH) {
    state.current += letter;
  }
}

function removeLetter() {
  state.current = state.current.slice(0, -1);
}

function submitGuess() {
  if (state.current.length < WORD_LENGTH) {
    showMessage("Not enough letters");
    shakeRow();
    return;
  }

  const guess = state.current;
  state.guesses.push(guess);
  state.current = "";

  if (guess === state.answer) {
    state.gameOver = true;
    showMessage("You got it! 🎉", true);
  } else if (state.guesses.length === MAX_GUESSES) {
    state.gameOver = true;
    showMessage(`The word was ${state.answer.toUpperCase()}`, true);
  }
}

// Every key press, real or on-screen, comes through here.
function handleKey(key) {
  if (state.gameOver) return;

  if (key === "enter") {
    submitGuess();
  } else if (key === "back" || key === "backspace") {
    removeLetter();
  } else if (/^[a-z]$/.test(key)) {
    addLetter(key);
  }

  render();
}

document.addEventListener("keydown", (event) => {
  if (event.ctrlKey || event.metaKey || event.altKey) return;
  handleKey(event.key.toLowerCase());
});

keyboardEl.addEventListener("click", (event) => {
  const button = event.target.closest(".key");
  if (button) {
    handleKey(button.dataset.key);
    button.blur(); // so pressing Enter later doesn't "click" it again
  }
});

document.getElementById("new-game").addEventListener("click", (event) => {
  startGame();
  event.currentTarget.blur();
});

function startGame() {
  state = newState();
  messageEl.textContent = "";
  render();
}

// ---------- Start! ----------

buildBoard();
buildKeyboard();
startGame();

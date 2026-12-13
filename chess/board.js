// ============================================================
// board.js: draws the chess board and lets you move pieces.
//
// How it works:
//   1. "game" comes from chess.js. It knows all the rules.
//   2. We remember which square you tapped ("selected").
//   3. draw() paints the whole board, based on the game.
//   4. When you tap a square, onSquareTap() decides what to do,
//      then calls draw() again.
// ============================================================

// ---------- 1. Settings ----------

// The shape for each kind of piece. Both colors use the solid
// shapes, and the CSS paints them white or black.
// (The "︎" stops phones and tablets from showing them as emoji.)
const PIECE_SHAPES = {
  k: "♚︎", // king
  q: "♛︎", // queen
  r: "♜︎", // rook
  b: "♝︎", // bishop
  n: "♞︎", // knight
  p: "♟︎", // pawn
};

const PIECE_NAMES = {
  k: "king", q: "queen", r: "rook", b: "bishop", n: "knight", p: "pawn",
};

// Columns are called "files" (a to h). Rows are "ranks" (1 to 8).
const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];

// ---------- 2. State (what we need to remember) ----------

const game = new Chess(); // a new game, with pieces in their starting spots
let selected = null;       // the square you tapped, like "e2", or null for none
let lastMove = null;       // the last move made, so we can light it up

// The parts of the page we change.
const boardEl = document.getElementById("board");
const statusEl = document.getElementById("status");
const newGameButton = document.getElementById("new-game");

// ---------- 3. Drawing ----------

function draw() {
  boardEl.innerHTML = ""; // wipe the old board

  // Where can the selected piece go? Ask chess.js.
  const moves = selected ? game.moves({ square: selected, verbose: true }) : [];
  const targets = moves.map((move) => move.to);

  const checkedKing = game.in_check() ? findKing(game.turn()) : null;

  // Make the 64 squares, starting at the top left (a8).
  for (let rank = 8; rank >= 1; rank--) {
    for (let f = 0; f < 8; f++) {
      const square = FILES[f] + rank; // like "e4"
      const piece = game.get(square); // like { type: "p", color: "w" }, or null

      const button = document.createElement("button");
      button.type = "button";
      button.classList.add("square");
      button.classList.add((f + rank) % 2 === 0 ? "dark" : "light");

      // Highlights
      if (lastMove && (square === lastMove.from || square === lastMove.to)) {
        button.classList.add("last-move");
      }
      if (square === selected) button.classList.add("selected");
      if (square === checkedKing) button.classList.add("check");
      if (targets.includes(square)) {
        button.classList.add("target");
        if (piece) button.classList.add("capture");
      }

      // The piece
      if (piece) {
        const span = document.createElement("span");
        span.classList.add("piece", piece.color === "w" ? "white" : "black");
        span.textContent = PIECE_SHAPES[piece.type];
        button.appendChild(span);
      }

      // Letters along the bottom, numbers down the left side
      if (rank === 1) addCoord(button, "file", FILES[f]);
      if (f === 0) addCoord(button, "rank", rank);

      // For screen readers: "e2, white pawn"
      button.setAttribute("aria-label", describe(square, piece));

      button.addEventListener("click", () => onSquareTap(square));
      boardEl.appendChild(button);
    }
  }

  statusEl.textContent = statusMessage();
}

function addCoord(button, kind, text) {
  const label = document.createElement("span");
  label.classList.add("coord", kind);
  label.textContent = text;
  button.appendChild(label);
}

function describe(square, piece) {
  if (!piece) return square;
  const color = piece.color === "w" ? "white" : "black";
  return square + ", " + color + " " + PIECE_NAMES[piece.type];
}

// Find the square of a king. color is "w" or "b".
function findKing(color) {
  for (const file of FILES) {
    for (let rank = 1; rank <= 8; rank++) {
      const piece = game.get(file + rank);
      if (piece && piece.type === "k" && piece.color === color) {
        return file + rank;
      }
    }
  }
  return null;
}

function statusMessage() {
  const player = game.turn() === "w" ? "White" : "Black";
  const other = game.turn() === "w" ? "Black" : "White";

  if (game.in_checkmate()) return "Checkmate! " + other + " wins! 🎉";
  if (game.in_stalemate()) return "Stalemate! It's a draw.";
  if (game.in_draw()) return "It's a draw.";
  if (game.in_check()) return "Check! " + player + " to move.";
  return player + " to move";
}

// ---------- 4. Tapping squares ----------

function onSquareTap(square) {
  if (game.game_over()) return; // nothing to do once the game ends

  // If a piece is already selected, try to move it here.
  if (selected) {
    // chess.js says no (returns null) if the move breaks the rules.
    // For now, a pawn that reaches the end always becomes a queen.
    const move = game.move({ from: selected, to: square, promotion: "q" });
    if (move) {
      lastMove = move;
      selected = null;
      draw();
      return;
    }
  }

  // Otherwise, select the piece you tapped (if it's your turn).
  // Tapping the same piece again un-selects it.
  const piece = game.get(square);
  if (piece && piece.color === game.turn() && square !== selected) {
    selected = square;
  } else {
    selected = null;
  }
  draw();
}

newGameButton.addEventListener("click", () => {
  game.reset();
  selected = null;
  lastMove = null;
  draw();
});

// ---------- 5. Start! ----------

draw();

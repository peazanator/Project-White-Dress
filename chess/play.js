// ============================================================
// play.js: free play. Two players take turns on one device.
// The drawing and tapping code lives in board.js.
// ============================================================

const game = new Chess(); // a new game, with pieces in their starting spots
let selected = null;       // the square you tapped, or null for none
let lastMove = null;       // the last move made, so we can light it up

const boardEl = document.getElementById("board");
const statusEl = document.getElementById("status");
const newGameButton = document.getElementById("new-game");

function draw() {
  drawBoard(boardEl, game, { selected: selected, lastMove: lastMove }, onSquareTap);
  statusEl.textContent = statusMessage();
}

function onSquareTap(square) {
  if (game.game_over()) return; // nothing to do once the game ends

  const result = tapSquare(game, selected, square);
  selected = result.selected;
  if (result.move) lastMove = result.move;
  draw();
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

newGameButton.addEventListener("click", () => {
  game.reset();
  selected = null;
  lastMove = null;
  draw();
});

draw(); // start!

// Affiche l'attente et envoie avec Entrée. Sans ce script, la page marche quand même.
const formulaire = document.querySelector("form");
const question = document.getElementById("question");
const attente = document.getElementById("attente");
const compteur = attente.querySelector("span");
let minuteur;

function reposer() {
  clearInterval(minuteur);
  attente.hidden = true;
  for (const bouton of formulaire.querySelectorAll("button")) bouton.disabled = false;
}

// Le champ peut grandir, mais une question tient sur une ligne : Entrée envoie, Maj + Entrée passe à la ligne.
question.addEventListener("keydown", (evenement) => {
  if (evenement.key !== "Enter" || evenement.shiftKey || evenement.isComposing) return;
  evenement.preventDefault();
  if (attente.hidden) formulaire.requestSubmit();
});

formulaire.addEventListener("submit", () => {
  const debut = Date.now();
  const afficher = () => {
    compteur.textContent = `${Math.round((Date.now() - debut) / 1000)} s`;
  };
  // Après l'envoi seulement : un bouton désactivé trop tôt ne transmettrait pas sa valeur.
  setTimeout(() => {
    for (const bouton of formulaire.querySelectorAll("button")) bouton.disabled = true;
    attente.hidden = false;
    afficher();
    minuteur = setInterval(afficher, 1000);
  }, 0);
});

// Retour en arrière dans le navigateur : la page revient telle qu'elle était, il faut la débloquer.
window.addEventListener("pageshow", reposer);

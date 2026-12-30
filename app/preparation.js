/* Préparer l'appel à un voisin avec Claude. Aucun écran ici. Testé par tests/test_preparation.py.
   Ni nom, ni adresse, ni note d'appel ne partent : le site est décrit par son activité, sa taille et ses prix. Claude ne calcule rien. */
const Preparation = ((K, A, An, P, S) => {
  const { mwh, montant, eur } = An, jma = d => d.split("-").reverse().join("/");
  /* Ce qui est vrai pour toute opération : de quoi répondre aux objections sans rien inventer. */
  const GENERAL = [
    "Il garde son fournisseur actuel pour tout ce que le solaire ne couvre pas, la nuit et l'hiver compris",
    "Aucuns travaux ni câble chez lui : l'électricité passe par le réseau existant, il faut seulement un compteur communicant",
    "Il paie toujours l'acheminement sur toute sa consommation : seule la fourniture change de prix",
    "Le prix et la durée sont écrits dans un contrat entre lui et le producteur, à négocier",
    "Un site ne peut être que dans une opération d'autoconsommation collective à la fois",
    "Pour vérifier l'économie, il faut une facture récente et son accord écrit pour lire sa courbe de consommation",
  ];

  /* c : la centrale, v : un voisin proposé (affinage.js), avec son prix et son économie. suivi : ses appels (suivi.js). */
  function faits(c, v, suivi) {
    const s = S.lire(suivi), k = v.contrat, sans = v.accise ? P.sansTaxe(v) : null, x = v.signe || {};
    return [
      `- Site à appeler : ${A.activite(v.naf2)}${v.naf2 === "98" ? ", un immeuble : chaque foyer doit donner son accord" : ""}`,
      `- Sa consommation : ${mwh(v.kwh_an)} par an (${v.source})${v.confiance === "A" && v.source === "mesuré" ? ", à cette adresse, qui peut regrouper plusieurs entreprises" : ""}`,
      ...(v.tendance?.alerte ? [`- Sa consommation baisse : ${K.nb(-v.tendance.ecart * 100)} % de moins que la moyenne de ${K.periode(v.tendance)}`] : []),
      `- ${c.producteurs ? `${c.producteurs.length} centrales solaires voisines : ${K.nb(c.kw)} kW en tout` : `Centrale solaire voisine : ${K.nb(c.kw)} kW`}, déjà en service${v.distance_m === null || v.distance_m === undefined ? "" : `, à environ ${K.nb(v.distance_m / 1000, 1)} km`}`,
      `- Part de ses besoins que la centrale couvrirait : environ ${K.nb(v.couverture * 100)} %`,
      `- Prix proposé, estimé, fourniture seule, hors TVA : ${v.prix === null ? "pas encore fixé" : eur(v.prix)}`,
      v.paye ? `- Prix qu'il paie aujourd'hui, fourniture seule : ${eur(v.paye)}, lu sur sa facture` : `- Prix qu'il paie aujourd'hui, fourniture seule, supposé d'après son contrat probable (${k.nom}) : ${eur(k.paye[1])}, de ${eur(k.paye[0])} à ${eur(k.paye[2])} selon la date de signature`,
      ...(v.accise ? [`- Taxe évitée en plus sur l'électricité partagée : ${K.nb(v.accise, v.accise < 10 ? 1 : 0)} €/MWh. La loi de finances 2027, votée et pas encore promulguée, y met fin`] : []),
      ...(v.economie ? [`- Pour lui, estimé : ${montant(v.economie[1])} par an, ${K.nb(v.gestion || 0)} € par an de gestion déduits ; de ${montant(v.economie[0])} à ${montant(v.economie[2])} selon son vrai prix`] : []),
      ...(sans !== null && v.economie ? [`- Si la taxe redevient due, estimé : ${montant(sans)} par an pour lui${sans < 50 ? ". Il ne faut donc pas mettre l'économie en avant" : ""}`] : []),
      ...(x.signature ? [`- Contrat signé le ${jma(x.signature)}`] : []), ...(x.fin ? [`- Son contrat finit le ${jma(x.fin)}`] : ["- Fin de son contrat : inconnue, à demander"]),
      ...(x.collective ? ["- Enedis signale déjà une autoconsommation collective chez lui : à vérifier avec lui"] : []),
      ...(x.minimum ? ["- Son contrat impose un volume minimum à acheter : le partage peut lui coûter une pénalité"] : x.minimum === false ? [] : ["- Volume minimum dans son contrat : inconnu, à demander"]),
      ...(k?.public ? ["- Site sans doute public : il faudra peut-être une mise en concurrence"] : []),
      ...(v.etat === "accord" ? ["- Il a déjà dit oui : l'appel sert à avoir sa facture et son accord écrit"] : []),
      ...(s ? [`- Déjà appelé : ${s.appels.length} fois, dernier résultat : ${S.ISSUES[s.appels.at(-1).issue].toLowerCase()}`] : ["- Jamais appelé"]),
      ...GENERAL.map(t => `- ${t}`),
    ].join("\n");
  }

  const consigne = f => `Tu prépares un appel pour Florent, de GREEN'01, bureau d'études en énergie. Il veut proposer à un professionnel d'acheter une partie de l'électricité d'une centrale solaire toute proche : c'est l'autoconsommation collective.

Règles :
- Appuie-toi seulement sur les faits ci-dessous. S'il manque une information, fais-en une question.
- Ne calcule, ne convertis et n'arrondis aucun chiffre : recopie-le avec son unité.
- Écris « environ » ou « estimé » dans toute phrase qui cite un prix, une économie ou un pourcentage. Ne promets rien, ne garantis rien.
- Les arguments parlent de son métier et de sa situation, pas de généralités. Si l'économie est faible ou fragile, choisis d'autres arguments.
- Les objections sont celles que ce site-là fera sans doute. Réponds franchement, même quand la réponse n'est pas à notre avantage.
- Des phrases à dire telles quelles au téléphone : vingt mots au plus, une seule idée. Vouvoiement, mots simples, sans jargon, sans tiret long.

Réponds seulement avec cet objet JSON :
{"accroche": "la première phrase, après bonjour", "arguments": ["trois arguments"], "objections": [{"dit": "ce qu'il répondra", "reponds": "ta réponse"}, "trois en tout"], "questions": ["trois questions au plus à lui poser"]}

Faits :
${f}`;

  const PROMESSE = /garanti|sans (?:aucun |le moindre )?risque|promis|promett|certifi|divis[ée]|assuré (?:de|d')/iu, PRUDENT = /environ|estim|suppos|ordre de grandeur|autour de|près de|à confirmer/iu;
  const texte = t => typeof t === "string" ? t.trim().replace(/\s*[—–]\s*/g, ", ").replace(/\*\*|`/g, "") : "";
  function nettoyer(r, f) {
    if (!Array.isArray(r?.arguments)) return null;
    const { sure } = An.controle(f); let retires = 0;
    const bon = t => { const ok = sure(t.replace(/GREEN['’]01/gi, "GREEN")) && !PROMESSE.test(t) && (!/[€%]/.test(t) || PRUDENT.test(t)); if (!ok) retires++; return ok; };
    const liste = (l, max) => (Array.isArray(l) ? l : []).map(texte).filter(Boolean).slice(0, max).filter(bon), accroche = texte(r.accroche);
    const objections = (Array.isArray(r.objections) ? r.objections : []).map(o => ({ dit: texte(o?.dit), reponds: texte(o?.reponds) })).filter(o => o.dit && o.reponds).slice(0, 3).filter(o => bon(o.reponds) && (sure(o.dit) || (retires++, false)));
    const net = { accroche: accroche && bon(accroche) ? accroche : "", arguments: liste(r.arguments, 3), objections, questions: liste(r.questions, 3) };
    return net.arguments.length || net.objections.length ? { ...net, retires } : null;
  }

  return { faits, consigne, nettoyer };
})(...(typeof module !== "undefined" ? [require("./calculs.js"), require("./affinage.js"), require("./analyse.js"), require("./prix.js"), require("./suivi.js")] : [Calculs, Affinage, Analyse, Prix, Suivi]));
if (typeof module !== "undefined") module.exports = Preparation;

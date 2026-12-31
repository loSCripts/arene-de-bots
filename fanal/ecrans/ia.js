/* L'IA, reliée par ta boîte privée. Sans elle, tout le reste marche : les blocs posent tes questions préparées. */
const Ia = { reliee: () => E.ia && E.ia !== "absente", prete: () => E.ia === "prete", preparer: async () => ({ ok: false, raison: "absente" }), tour: async () => { throw { raison: "panne" }; }, vider() {} };

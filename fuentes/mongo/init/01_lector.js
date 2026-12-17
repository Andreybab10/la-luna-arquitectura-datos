// Se ejecuta una sola vez, cuando el volumen mongo_datos está vacío.
// Crea el usuario de solo lectura sobre la base de formularios.
db.getSiblingDB("la_luna_campo").createUser({
  user: "lector",
  pwd: process.env.MONGO_CLAVE_LECTOR,
  roles: [{ role: "read", db: "la_luna_campo" }],
});

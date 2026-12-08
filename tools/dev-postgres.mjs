import EmbeddedPostgres from "embedded-postgres";
import path from "path";
import { fileURLToPath } from "url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const pg = new EmbeddedPostgres({
  databaseDir: path.join(root, "storage", "pgdata"),
  user: "placement",
  password: "placement",
  port: 5433,
  persistent: true,
});

try {
  await pg.initialise();
} catch (error) {
  const message = error instanceof Error ? error.message : String(error);
  if (!/already|exists/i.test(message)) throw error;
}

await pg.start();

try {
  await pg.createDatabase("placement");
} catch (error) {
  const message = error instanceof Error ? error.message : String(error);
  if (!/already|exists/i.test(message)) throw error;
}

console.log("PostgreSQL ready on 127.0.0.1:5433 database placement");
await new Promise(() => {});

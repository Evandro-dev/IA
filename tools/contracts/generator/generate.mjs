import { text } from "node:stream/consumers";
import openapiTS, { astToString } from "openapi-typescript";

// A JSON object keeps the generator independent of paths, URLs and editor settings.
const schema = JSON.parse(await text(process.stdin));
const ast = await openapiTS(schema, {
  defaultNonNullable: false,
  silent: true,
});
process.stdout.write(
  "// Gerado por tools.contracts generate --internal. Não editar.\n" +
    astToString(ast),
);

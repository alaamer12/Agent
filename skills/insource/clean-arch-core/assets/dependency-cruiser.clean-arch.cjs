/** @type {import('dependency-cruiser').IConfiguration} */
module.exports = {
  forbidden: [
    {
      name: "domain-must-not-import-outer-layers",
      comment: "Circle 1 (domain) is pure Functional Core. Never import application, adapters, providers, or infra.",
      severity: "error",
      from: { path: "(^|/)domain/" },
      to: { path: "(^|/)(application|use-cases|adapters|providers|infrastructure|infra|main)/" },
    },
    {
      name: "domain-must-remain-framework-free",
      comment: "Circle 1 (domain) must stay free of ORMs, HTTP frameworks, UI libraries, and vendor SDKs.",
      severity: "error",
      from: { path: "(^|/)domain/" },
      to: {
        path: "node_modules/(@prisma|prisma|drizzle-orm|typeorm|mongoose|next|react|express|fastify|stripe|@aws-sdk)/",
      },
    },
    {
      name: "application-must-not-import-adapters-or-infra",
      comment: "Circle 2 (application) must invert volatile calls via inner-owned Ports.",
      severity: "error",
      from: { path: "(^|/)(application|use-cases)/" },
      to: { path: "(^|/)(adapters|infrastructure|infra|main)/" },
    },
    {
      name: "application-must-remain-framework-free",
      comment: "Circle 2 (application) must not import ORMs, HTTP frameworks, or third-party vendor SDKs directly.",
      severity: "error",
      from: { path: "(^|/)(application|use-cases)/" },
      to: {
        path: "node_modules/(@prisma|prisma|drizzle-orm|typeorm|mongoose|next|react|express|fastify|stripe|@aws-sdk)/",
      },
    },
    {
      name: "no-driving-adapter-bypassing-application-to-driven-adapter",
      comment: "Driving adapters (http/actions/cli) must call application Use Cases or Query Handlers, never DB adapters directly.",
      severity: "error",
      from: { path: "(^|/)adapters/(http|web|api|actions|cli)/" },
      to: { path: "(^|/)adapters/(db|sql|prisma|drizzle|persistence|repositories)/" },
    },
    {
      name: "no-circular-dependencies",
      comment: "Component dependency graph must remain a strict DAG (Acyclic Dependencies Principle).",
      severity: "error",
      from: { pathNot: "^node_modules" },
      to: { circular: true },
    },
  ],
  options: {
    doNotFollow: { path: "node_modules" },
    tsPreCompilationDeps: true,
    enhancedResolveOptions: {
      exportsFields: ["exports"],
      conditionNames: ["import", "require", "node", "default"],
    },
  },
};

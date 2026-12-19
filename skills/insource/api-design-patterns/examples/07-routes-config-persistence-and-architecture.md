# Examples 07: Routes, Config SSOT, Persistence & Handler Architecture (`BEFORE` vs. `AFTER`)

---

## Contrast 1: Hardcoded Routes & Scattered Env Checks vs. Route Registry & Config SSOT (Module 34)

### BEFORE (Scattered Strings, Duplicated Prefixes & `hostname === "localhost"`)
```typescript
// src/routes/users.ts
app.get("/api/v1/getUsers", async (req, res) => { ... });
app.get("/api/v1/users/:id/courses", async (req, res) => {
  const locale = "en"; // Duplicated in 9 files even though DB stores tenant defaultLocale!
  if (req.hostname === "localhost") { // Scattered dev shortcut!
    return res.json(FAKE_COURSES);    // Fake fixture leaked into production handler!
  }
});

// src/clients/web.ts
const res = await fetch(`/api/v1/users/${userId}/courses`); // Unencoded hardcoded string!
```

### AFTER (Centralized Route Registry, Versioned Router Grouping & Startup-Validated Config)
```typescript
// src/config/env.ts (Validated once at startup; fails fast on boot)
export const config = EnvSchema.parse(process.env); // { mode, isProduction, databaseUrl, defaultLocale, corsOrigins }

// src/api/v1/routes.ts (Single Source of Truth shared by server, SDK, and tests)
export const API_V1_PREFIX = "/api/v1" as const;
export const v1Paths = {
  users: "/users",
  userCourses: "/users/:userId/courses",
} as const;
export const v1Url = {
  userCourses: (userId: UserId) => `${API_V1_PREFIX}/users/${encodeURIComponent(userId)}/courses`,
} as const;

// src/api/v1/index.ts (Prefix declared ONCE at mount point)
app.route(API_V1_PREFIX, v1Router);
```

---

## Contrast 2: Fake Persistence, ORM Leakage & Mass Assignment vs. Strict DTO + Repository (Modules 35 & 36)

### BEFORE (In-Memory Upload Stub, Raw ORM Entity Leak & Mass Assignment)
```typescript
const uploadedFiles = new Map<string, Buffer>(); // Fake persistence -> lost on restart!

app.post("/api/v1/users", async (req, res) => {
  try {
    // 1. Mass assignment: attacker sends { "role": "admin", "emailVerified": true }!
    // 2. Returns raw ORM row including passwordHash & internal flags!
    const user = await prisma.user.create({ data: req.body });
    return res.json(user);
  } catch (e) {} // 3. Empty catch swallows failure -> request hangs forever!
});
```

### AFTER (Allowlisted Input DTO, Real Persistence, Narrow Types, Explicit Response DTO & Mapped Errors)
```typescript
const CreateUserInputSchema = UserBaseSchema.pick({ email: true, displayName: true }).strict();

app.post(v1Paths.users, async (req, res, next) => {
  try {
    const input = CreateUserInputSchema.parse(req.body); // Narrow validated input ONLY!
    const user = await userService.createUser(input);    // Real DB + constraint alignment
    return res.status(201).json(toUserResponseDto(user)); // Allowlisted public fields ONLY!
  } catch (err) {
    return next(mapDomainOrDbError(err)); // Translates SQLSTATE 23505 -> 409 Conflict (RFC 9457)
  }
});
```

**Same handler contract — Python (FastAPI + Pydantic):**
```python
from pydantic import BaseModel, ConfigDict

class CreateUserIn(BaseModel):
    model_config = ConfigDict(extra="forbid")  # mass assignment is impossible
    email: EmailStr
    display_name: str

@router.post("/users", status_code=201)
def create_user(body: CreateUserIn, svc: UserService = Depends(get_user_service)):
    try:
        user = svc.create_user(body)         # real DB + aligned constraints
        return UserOut.model_validate(user)  # allowlisted public fields only
    except DomainError as e:
        raise to_problem_details(e)          # e.g. SQLSTATE 23505 -> 409 (RFC 9457)
```

**Same handler contract — Go (`net/http`):**
```go
type createUserIn struct {
	Email       string `json:"email" validate:"required,email"`
	DisplayName string `json:"displayName" validate:"required"`
} // decoder configured with DisallowUnknownFields — mass assignment rejected

func (h *UsersHandler) CreateUser(w http.ResponseWriter, r *http.Request) {
	var in createUserIn
	if err := decodeStrictJSON(r, &in); err != nil { // unknown fields + bad types -> 400
		writeProblem(w, http.StatusBadRequest, "VALIDATION_FAILED", err)
		return
	}
	user, err := h.svc.CreateUser(r.Context(), in)
	if err != nil {
		writeProblem(w, mapDomainError(err)) // SQLSTATE 23505 -> 409, RFC 9457 body
		return
	}
	w.WriteHeader(http.StatusCreated)
	json.NewEncoder(w).Encode(toUserResponseDTO(user)) // allowlisted fields only
}
```

---

## Contrast 3: God-Handler + `if/else` Chain vs. Thin Handler, Dispatch Table & Testing Seam (Module 37)

### BEFORE (Monolithic Handler With No Seam & `if/else` Explosion)
```typescript
app.post("/api/v1/exports", async (req, res) => {
  if (req.body.dest.type === "s3") { /* 80 lines of AWS SDK */ }
  else if (req.body.dest.type === "gcs") { /* 80 lines of GCS SDK */ }
  else if (req.body.dest.type === "samba") { /* 80 lines of SMB */ }
  else { throw new Error("Something went wrong"); } // Generic error!
});
```

### AFTER (Typed Dispatch Registry + Injectable Seam Tested in 2ms)
```typescript
type DestinationType = "s3" | "gcs" | "samba";
const destinationAdapters: Record<DestinationType, DestinationAdapter> = {
  s3: s3Adapter,
  gcs: gcsAdapter,
  samba: sambaAdapter,
};

// Pure domain seam: testable for 1 record without spinning up queues or real S3!
export async function executeExport(input: ExportInput, adapters = destinationAdapters): Promise<ExportResult> {
  const adapter = adapters[input.destination.type];
  if (!adapter) {
    throw new ValidationAppError("UNSUPPORTED_DESTINATION", { field: "destination.type" });
  }
  return adapter.write(input);
}
```

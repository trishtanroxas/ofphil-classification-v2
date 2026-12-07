# OFPHIL — Vercel Deployment Fix Report

## 1. Root Cause of the Deployment Failure

The Vercel preview deployment failure (`Command "npm run build" exited with 1`) on branch `tope` (commit `d363258`) — which **also existed on the authoritative `master` branch (`29a41bc`)** — was caused by a **TypeScript JSX compilation error (`TS17001`)** in `frontend/src/app/annotator/page.tsx`.

Specifically, during an earlier merge of annotator features, `<AnnotatorV3SignaturePanel>` received **two duplicate `onMaskSaved` props** (at line 2089 and line 2093):
- Line 2089: `onMaskSaved={() => setMaskRefreshKey((k) => k + 1)}`
- Line 2093: `onMaskSaved={() => { setQueueRefreshToken((t) => t + 1); ... }}`

While Next.js SWC compiled the bundle, Next.js's built-in TypeScript type-checking phase (`Linting and checking validity of types ...`) failed with exit code 1.

---

## 2. Original Build Error

```text
> ofphil-classification-v2@2.0.0 build
> next build

   ▲ Next.js 15.5.29
   - Environments: .env.local

   Creating an optimized production build ...
 ✓ Compiled successfully in 8.0s
   Linting and checking validity of types ...
Failed to compile.

./src/app/annotator/page.tsx:2093:23
Type error: JSX elements cannot have multiple attributes with the same name.

  2091 |                         .filter((b, i) => i !== primaryIdx && !/signature|stamp|seal|logo/i.test(`${b.label} ${b.box_type}`))
  2092 |                         .map((b) => ({ x: b.x, y: b.y, w: b.w, h: b.h }))}
> 2093 |                       onMaskSaved={() => {
       |                       ^
  2094 |                         setQueueRefreshToken((t) => t + 1);
  2095 |                         if (autoAdvanceQueue && queueItemsRef.current.length > 0) {
  2096 |                           const list = queueItemsRef.current;
Next.js build worker exited with code: 1 and signal: null
```

`npx tsc --noEmit` confirmed this was the sole TypeScript error across the entire `frontend/` codebase.

---

## 3. Exact Files Modified

- `frontend/src/app/annotator/page.tsx` (lines 2089–2095)

No ML models, datasets, annotations, backend files, or evaluation reports were modified.

---

## 4. Explanation of Fix

Merged the two duplicate `onMaskSaved` callbacks on `<AnnotatorV3SignaturePanel>` into a single `onMaskSaved` handler so that **both** behaviors execute on mask save:
1. `setMaskRefreshKey((k) => k + 1)` — refreshes the mask overlay state.
2. `setQueueRefreshToken((t) => t + 1)` and the `autoAdvanceQueue` progression logic — refreshes the correction queue and advances to the next uncompleted item when enabled.

No TypeScript or ESLint checks were disabled or bypassed.

---

## 5. Git Branch Containing the Fix

- **Active branch:** `master` (based on `29a41bc`)
- **Commit / Push status:** **Not committed or pushed** (per strict instructions requiring explicit approval before committing, pushing, or redeploying).
- **Note for `tope` branch:** Because `frontend/src/app/annotator/page.tsx` is identical around lines 2089–2095 on `tope` (`d363258`), applying the same single-hunk fix (or merging `master` into `tope` once approved) will resolve the `tope` preview deployment as well.

---

## 6. Final Build Output

- `npx tsc --noEmit` → **Passed (exit code 0, `TSC_OK`)**
- `npm run build` (`next build` on Next.js `15.5.29`, Node `v24.11.0`, npm `11.6.1`) → **Passed (exit code 0)**
  - Compiled successfully in `4.7s`
  - Linting and type validity check passed
  - Generated all **35/35** static and dynamic routes cleanly (including `/annotator`, `/assessment`, `/documents`, `/portal`, `/dashboard`, and all `/admin/*` routes)
  - First Load JS shared by all: `103 kB`

---

## 7. Remaining Warnings

- **Build warnings:** None (zero blocking errors and zero compiler warnings in `next build`).
- **Bundle safety check:** Verified that zero ML checkpoints or datasets (`*.pt`, `*.pth`, `*.safetensors`, `*.joblib`, `*.cbm`, `*.csv`) exist inside `frontend/`.

---

## 8. Required Vercel Configuration Checks

- **Root Directory:** Set to `frontend` in Vercel Project Settings (`frontend/vercel.json` specifies `"buildCommand": "npm run build"`, `"outputDirectory": ".next"`, `"framework": "nextjs"`).
- **Environment Variables:** Ensure `BACKEND_INTERNAL_URL` (used by `frontend/next.config.js` to rewrite `/api/v1/:path*`) and any `NEXT_PUBLIC_*` API base URL variables are configured in Vercel for Preview and Production environments so API calls do not fall back to `http://127.0.0.1:8000`.

---

## 9. Deployment Readiness Status

**READY FOR COMMIT & REDEPLOYMENT** (pending explicit user approval to commit and push the fix in `frontend/src/app/annotator/page.tsx`).

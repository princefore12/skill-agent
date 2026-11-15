# Templates Zod Pro Max — Full-Stack TypeScript

## 1. Validation des Variables d'Environnement (`src/env.ts`)

```typescript
import { z } from 'zod';

const EnvSchema = z.object({
  NODE_ENV: z.enum(['development', 'test', 'production']).default('development'),
  DATABASE_URL: z.string().url(),
  JWT_SECRET: z.string().min(32, 'JWT_SECRET doit faire au moins 32 caractères'),
  NEXT_PUBLIC_APP_URL: z.string().url(),
});

export const env = EnvSchema.parse(process.env);
```

---

## 2. Wrapper Server Action / API Sécurisé (`src/lib/safe-action.ts`)

```typescript
import { z } from 'zod';

type ActionResult<T> =
  | { ok: true; data: T }
  | { ok: false; fieldErrors?: Record<string, string[]>; message: string };

export function createSafeAction<TSchema extends z.ZodTypeAny, TOutput>(
  schema: TSchema,
  handler: (data: z.infer<TSchema>) => Promise<TOutput>
) {
  return async (rawInput: unknown): Promise<ActionResult<TOutput>> => {
    const parsed = schema.safeParse(rawInput);
    if (!parsed.success) {
      return {
        ok: false,
        message: 'Validation échouée',
        fieldErrors: parsed.error.flatten().fieldErrors as Record<string, string[]>,
      };
    }

    const data = await handler(parsed.data);
    return { ok: true, data };
  };
}
```

---

## 3. Schéma Avancé : Union Discriminée + Sécurité + `.superRefine`

```typescript
import { z } from 'zod';

export const UserIdSchema = z.string().uuid().brand<'UserId'>();

export const CheckoutPaymentSchema = z.discriminatedUnion('method', [
  z.object({
    method: z.literal('card'),
    cardToken: z.string().trim().min(10).max(128),
  }).strict(),
  z.object({
    method: z.literal('bank_transfer'),
    iban: z.string().trim().min(15).max(34),
    reference: z.string().trim().max(64).optional(),
  }).strict(),
]);

export const PasswordChangeSchema = z
  .object({
    password: z.string().min(12).max(128),
    confirmPassword: z.string().min(12).max(128),
  })
  .strict()
  .superRefine((data, ctx) => {
    if (data.password !== data.confirmPassword) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['confirmPassword'],
        message: 'validation.password.mismatch',
      });
    }
  });

export type CheckoutPaymentInput = z.infer<typeof CheckoutPaymentSchema>;
```

---

## 4. Error Map i18n Centralisée (`src/schemas/error-map.ts`)

```typescript
import { z } from 'zod';

export const frenchErrorMap: z.ZodErrorMap = (issue, ctx) => {
  if (issue.code === z.ZodIssueCode.too_small && issue.type === 'string') {
    return { message: `Minimum ${issue.minimum} caractère(s) requis` };
  }
  if (issue.code === z.ZodIssueCode.too_big && issue.type === 'string') {
    return { message: `Maximum ${issue.maximum} caractères autorisés` };
  }
  if (issue.code === z.ZodIssueCode.invalid_string && issue.validation === 'email') {
    return { message: 'Adresse email invalide' };
  }
  return { message: ctx.defaultError };
};

// À enregistrer une fois au boot : z.setErrorMap(frenchErrorMap);
```

---

## 5. Formulaire React Hook Form (`components/CheckoutForm.tsx`)

```tsx
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { CheckoutPaymentSchema, type CheckoutPaymentInput } from '@/schemas/checkout';

export function CheckoutForm() {
  const form = useForm<CheckoutPaymentInput>({
    resolver: zodResolver(CheckoutPaymentSchema),
    defaultValues: { method: 'card', cardToken: '' },
  });

  const onSubmit = async (values: CheckoutPaymentInput) => {
    // `values` est strictement typé selon `method`
  };

  return <form onSubmit={form.handleSubmit(onSubmit)}>{/* champs */}</form>;
}
```

---

## 6. Validation Upload, Query Array (`z.preprocess`) & Pagination (ECC v2)

```typescript
const ALLOWED_MIME_TYPES = ['image/png', 'image/jpeg', 'image/webp', 'application/pdf'] as const;

export const UploadFileSchema = z.object({
  name: z.string().trim().min(1).max(255),
  size: z.number().int().positive().max(5 * 1024 * 1024, 'Fichier limité à 5 Mo'),
  type: z.enum(ALLOWED_MIME_TYPES),
}).strict();

export const TagsQuerySchema = z.preprocess(
  (val) => (typeof val === 'string' ? val.split(',').map((s) => s.trim()).filter(Boolean) : val),
  z.array(z.string().min(1).max(40)).max(20)
);

export const CursorPaginationSchema = z.object({
  cursor: z.string().uuid().optional(),
  limit: z.coerce.number().int().min(1).max(100).default(20),
}).strict();
```

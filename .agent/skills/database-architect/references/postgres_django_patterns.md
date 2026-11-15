# Patterns Base de Données — PostgreSQL, Django ORM & Prisma

## 1. Indexation & Contraintes Django Propres

```python
from django.db import models
from django.db.models import Q


class Invoice(models.Model):
    organization = models.ForeignKey("orgs.Organization", on_delete=models.CASCADE, db_index=True)
    status = models.CharField(max_length=24)
    amount_cents = models.BigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=["organization", "status", "-created_at"], name="idx_inv_org_status_dt"),
            models.Index(
                fields=["created_at"],
                condition=Q(status="pending"),
                name="idx_inv_pending_created",
            ),
        ]
        constraints = [
            models.CheckConstraint(check=Q(amount_cents__gte=0), name="chk_invoice_amount_non_neg"),
        ]
```

---

## 2. Index PostgreSQL Sans Verrou (Django Migration)

```python
from django.contrib.postgres.operations import AddIndexConcurrently
from django.db import migrations, models


class Migration(migrations.Migration):
    atomic = False  # Obligatoire pour CREATE INDEX CONCURRENTLY

    operations = [
        AddIndexConcurrently(
            model_name="invoice",
            index=models.Index(fields=["status", "-created_at"], name="idx_inv_status_dt_conc"),
        ),
    ]
```

---

## 3. Row Level Security (RLS) PostgreSQL Multi-Tenant

```sql
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_policy ON invoices
  USING (organization_id = current_setting('app.current_org_id', true)::uuid)
  WITH CHECK (organization_id = current_setting('app.current_org_id', true)::uuid);
```

---

## 4. Pagination par Curseur (Keyset)

```sql
-- Au lieu de OFFSET 50000 LIMIT 20 (scanne 50020 lignes) :
SELECT id, created_at, total_cents
FROM invoices
WHERE organization_id = $1
  AND (created_at, id) < ($2, $3)
ORDER BY created_at DESC, id DESC
LIMIT 20;
```

# Templates Flutter Pro Max — Dart 3, Riverpod 2.x & Clean Architecture

## 1. Entité Immuable & État Scellé (`domain/`)

```dart
import 'package:freezed_annotation/freezed_annotation.dart';

part 'invoice.freezed.dart';
part 'invoice.g.dart';

@freezed
class Invoice with _$Invoice {
  const factory Invoice({
    required String id,
    required String customerName,
    required int amountCents,
    required bool isPaid,
  }) = _Invoice;

  factory Invoice.fromJson(Map<String, dynamic> json) => _$InvoiceFromJson(json);
}

sealed class CheckoutStep {
  const CheckoutStep();
}

final class CheckoutIdle extends CheckoutStep {
  const CheckoutIdle();
}

final class CheckoutSubmitting extends CheckoutStep {
  const CheckoutSubmitting();
}

final class CheckoutSuccess extends CheckoutStep {
  const CheckoutSuccess(this.invoice);
  final Invoice invoice;
}
```

---

## 2. Repository Contrat & Implémentation (`domain/` + `data/`)

```dart
abstract interface class InvoiceRepository {
  Future<List<Invoice>> fetchInvoices();
  Future<void> markAsPaid(String invoiceId);
}
```

---

## 3. Contrôleur Riverpod `@riverpod` (`presentation/`)

```dart
import 'package:riverpod_annotation/riverpod_annotation.dart';

part 'invoices_controller.g.dart';

@riverpod
class InvoicesController extends _$InvoicesController {
  @override
  Future<List<Invoice>> build() async {
    return ref.watch(invoiceRepositoryProvider).fetchInvoices();
  }

  Future<void> markAsPaid(String invoiceId) async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(() async {
      await ref.read(invoiceRepositoryProvider).markAsPaid(invoiceId);
      return ref.read(invoiceRepositoryProvider).fetchInvoices();
    });
  }
}
```

---

## 4. Widget Pur avec `.select()`, `const` et `ListView.builder`

```dart
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class InvoicesScreen extends ConsumerWidget {
  const InvoicesScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final isLoading = ref.watch(
      invoicesControllerProvider.select((async) => async.isLoading),
    );
    final invoicesAsync = ref.watch(invoicesControllerProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Factures'),
        actions: [
          if (isLoading)
            const Padding(
              padding: EdgeInsets.only(right: 16),
              child: SizedBox(width: 20, height: 20, child: CircularProgressIndicator(strokeWidth: 2)),
            ),
        ],
      ),
      body: invoicesAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (err, _) => Center(child: Text('Erreur de chargement : $err')),
        data: (items) {
          if (items.isEmpty) {
            return const Center(child: Text('Aucune facture pour le moment.'));
          }
          return ListView.builder(
            itemCount: items.length,
            itemBuilder: (context, index) {
              final invoice = items[index];
              return ListTile(
                key: ValueKey(invoice.id),
                title: Text(invoice.customerName),
                subtitle: Text('${(invoice.amountCents / 100).toStringAsFixed(2)} €'),
                trailing: invoice.isPaid
                    ? const Icon(Icons.check_circle, semanticLabel: 'Payée')
                    : TextButton(
                        onPressed: () => ref.read(invoicesControllerProvider.notifier).markAsPaid(invoice.id),
                        child: const Text('Payer'),
                      ),
              );
            },
          );
        },
      ),
    );
  }
}
```

---

## 5. Configuration `GoRouter` Réactive

```dart
final routerProvider = Provider<GoRouter>((ref) {
  final isAuthenticated = ref.watch(authStateProvider);

  return GoRouter(
    initialLocation: '/invoices',
    redirect: (context, state) {
      final loggingIn = state.matchedLocation == '/login';
      if (!isAuthenticated && !loggingIn) return '/login';
      if (isAuthenticated && loggingIn) return '/invoices';
      return null;
    },
    routes: [
      GoRoute(path: '/login', builder: (_, __) => const LoginScreen()),
      GoRoute(path: '/invoices', builder: (_, __) => const InvoicesScreen()),
    ],
  );
});
```

---

## 6. Intercepteur Dio Single-Flight Refresh Token (ECC v2)

```dart
import 'dart:async';
import 'package:dio/dio.dart';

class AuthInterceptor extends QueuedInterceptor {
  AuthInterceptor(this._dio, this._tokenStore, this._refreshClient);

  final Dio _dio;
  final TokenStore _tokenStore;
  final Dio _refreshClient;
  Completer<String?>? _refreshCompleter;

  @override
  Future<void> onRequest(RequestOptions options, RequestInterceptorHandler handler) async {
    final token = await _tokenStore.readAccessToken();
    if (token != null) {
      options.headers['Authorization'] = 'Bearer $token';
    }
    handler.next(options);
  }

  @override
  Future<void> onError(DioException err, ErrorInterceptorHandler handler) async {
    if (err.response?.statusCode != 401 || err.requestOptions.extra['_retried'] == true) {
      return handler.next(err);
    }

    final newToken = await _refreshSingleFlight();
    if (newToken == null) {
      await _tokenStore.clear();
      return handler.next(err);
    }

    final retryOptions = err.requestOptions..extra['_retried'] = true;
    retryOptions.headers['Authorization'] = 'Bearer $newToken';
    final response = await _dio.fetch(retryOptions);
    return handler.resolve(response);
  }

  Future<String?> _refreshSingleFlight() async {
    if (_refreshCompleter != null) return _refreshCompleter!.future;
    _refreshCompleter = Completer<String?>();
    try {
      final refresh = await _tokenStore.readRefreshToken();
      final res = await _refreshClient.post('/auth/refresh/', data: {'refresh': refresh});
      final access = res.data['access'] as String?;
      if (access != null) await _tokenStore.saveAccessToken(access);
      _refreshCompleter!.complete(access);
      return access;
    } catch (_) {
      _refreshCompleter!.complete(null);
      return null;
    } finally {
      _refreshCompleter = null;
    }
  }
}
```

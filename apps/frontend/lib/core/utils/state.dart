/// The one door to the library that keeps the state of the pages, under names of our own.
/// Another library takes its place here and gives these names its own classes; no page changes.
library;

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_riverpod/misc.dart';

export 'package:flutter_riverpod/flutter_riverpod.dart'
    show AsyncValueExtensions, ProviderListenableSelect;

/// Holds a state and the ways to change it.
typedef Store<S> = Notifier<S>;

/// A [Store] whose first state has to be loaded.
typedef LoadingStore<S> = AsyncNotifier<S>;

/// The name under which the pages find a [Store].
typedef StoreProvider<C extends Store<S>, S> = NotifierProvider<C, S>;

/// One shared object or value, made at the first use.
typedef SharedProvider<T> = Provider<T>;

/// One value that is loaded once.
typedef LoadedProvider<T> = FutureProvider<T>;

/// A loaded value, as a [LoadingStore] sets it.
typedef LoadedValue<T> = AsyncData<T>;

/// What a page or a widget reads the state with.
typedef StateReader = WidgetRef;

/// What a provider reads other providers with.
typedef StateLink = Ref;

typedef ReadingWidget = ConsumerWidget;
typedef ReadingStatefulWidget = ConsumerStatefulWidget;
typedef ReadingState<W extends ReadingStatefulWidget> = ConsumerState<W>;

/// The part of the app that shares one state; inside it a provider can be replaced.
typedef StateScope = ProviderScope;

/// The state without a page around it, for a test.
typedef StateBox = ProviderContainer;

/// One value for each question. It goes when nobody shows it, and a failed one is asked again only by the owner.
FutureProviderFamily<T, A> loadedFor<T, A>(
  Future<T> Function(StateLink ref, A question) load,
) => FutureProvider.autoDispose.family<T, A>(load, retry: (_, _) => null);

/// One [LoadingStore] for each question, with the same rules as [loadedFor].
AsyncNotifierProviderFamily<C, S, A> storeFor<C extends LoadingStore<S>, S, A>(
  C Function(A question) make,
) => AsyncNotifierProvider.autoDispose.family<C, S, A>(
  make,
  retry: (_, _) => null,
);

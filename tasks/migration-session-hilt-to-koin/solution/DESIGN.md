# Reference solution design: android-bench/efflora__session-hilt-to-koin

Written by the reference solution's author with `solution.patch`; the program copies it here.

## Overview

The app's dependency injection moves from Dagger Hilt to Koin 4.1.1 (runtime DSL). Every class Hilt constructed now has an explicit Koin definition. Classes Hilt kept as singletons become `single`, the others `factory`. ViewModels become `viewModel`, and the nine workers become `worker` definitions. These definitions are grouped into one module per domain, plus one module per flavor or build-type source set. Koin is started once at the beginning of ApplicationContext.onCreate. Every definition is created on first use, so the startup order (database migration first, the database-using startup components only after it completes) is unchanged. WorkManager keeps on-demand initialization through Configuration.Provider, with a KoinWorkerFactory.

## Modules changed

- `:app`: app/build.gradle.kts drops the Hilt plugin, the hilt-compiler and androidx.hilt-compiler KSP processors, hilt-android, hilt-work and hilt-navigation-compose. It adds the Koin BOM 4.1.1 with koin-android, koin-androidx-compose and koin-androidx-workmanager. KSP stays for Glide.
- `build.gradle.kts`: The root build file no longer declares the Hilt Gradle plugin.
- `gradle`: libs.versions.toml drops the Dagger/Hilt and androidx.hilt versions, libraries and plugin, and adds the Koin version, BOM and the three Koin libraries.
- `app/src/main`: New Koin modules: appModule, libSessionModule, apiModule, databaseModule, groupsModule, notificationModule, proModule and conversationModule, gathered in koinModules. The former @Provides bodies moved into these modules, and the Hilt module files, DatabaseBindings and the DatabaseComponent entry point were deleted. Hilt annotations were removed from about 360 classes. dagger.Lazy became kotlin.Lazy and javax Provider became a function type. Qualifiers became Koin named qualifiers (MANAGER_SCOPE, PUSH_PROCESSING_SEMAPHORE, one per ApiExecutor typealias). Entry points use by inject(); Java services, receivers and dialogs use KoinJavaComponent. View-model call sites use viewModel()/koinViewModel() with parametersOf for runtime arguments. ApplicationContext starts Koin and provides the KoinWorkerFactory.
- `app/src/play`: playModule replaces the Play subscription and review Hilt modules: PlayStoreSubscriptionManager bound to SubscriptionManager, PlayStoreReviewManager bound to StoreReviewManager, and the Play ReviewManager. The file also declares the flavor's flavorModules list.
- `app/src/firebaseCommon`: firebaseModule replaces FirebasePushModule: FirebaseTokenFetcher is bound to TokenFetcher. FirebasePushService injects with by inject().
- `app/src/nonPlayCommon`: nonPlayModule replaces DefaultSubscriptionModule and StoreReviewManagerModule: the NoOp subscription manager is a SubscriptionManager contribution, and NoOpStoreReviewManager is bound to StoreReviewManager.
- `app/src/website`: websiteModule replaces NoOpPushModule: NoOpTokenFetcher is bound to TokenFetcher. The file also declares the flavor's flavorModules list.
- `app/src/huawei`: huaweiModule replaces HuaweiPushModule: HuaweiTokenFetcher is bound to TokenFetcher. HuaweiPushService injects with by inject(). The file also declares the flavor's flavorModules list.
- `app/src/fdroid`: New FlavorModules.kt listing firebaseModule and nonPlayModule for the fdroid flavor.
- `app/src/debug`: buildTypeModule provides the debug DatabaseInspector; the class loses its Hilt annotations.
- `app/src/nonDebug`: buildTypeModule provides the no-op DatabaseInspector; the class loses its Hilt annotations.
- `app/src/test`: ProPreLaunchGateTest, SyncToSelfTest and MissedMessageEventsTest now use kotlin.Lazy and lambdas instead of dagger.Lazy and javax Provider. Every test method and assertion is kept.

## Where the state lives

No new user-visible state. App-wide singletons live in Koin's global container (GlobalContext), started in ApplicationContext.onCreate and alive for the whole process. Each singleton is created on its first lookup. View-model state stays in the ViewModelStore of each activity, fragment or navigation entry, as before. Runtime arguments reach view models through parametersOf, in the same order as the former assisted create(...).

## Interfaces with the existing code

Entry point: ApplicationContext.onCreate calls startKoin { androidContext(app); modules(koinModules) }. workManagerConfiguration returns a Configuration with KoinWorkerFactory, which looks workers up by class name. getSystemService(MESSAGING_MODULE_SERVICE) returns MessagingModuleConfiguration from Koin. OnAppStartupComponents is unchanged: it resolves DeferredStartupComponents through a function only after DatabaseMigrationManager.migrationState reaches Completed. AuthAwareComponents holds kotlin.Lazy components. The existing assisted Factory interfaces (jobs, API requests, pollers, Coil fetcher, preference storage) are kept and implemented by Koin factory definitions. The databases still receive the open helper as a function that resolves on each use.

## Known trade-offs

- Fields in Kotlin entry points are resolved on first use (by inject()) instead of at onCreate as Hilt did. This is lazier and safer while the migration has not completed, but the moment objects get created changes.
- Koin checks the graph at runtime, not at compile time. A missing definition surfaces only when the object is first requested.
- The ApiExecutor typealiases share one class, so they need explicit qualifiers. Code that injects them must pass the qualifier.
- Assisted factories are anonymous implementations inside the modules. Their dependencies are resolved when create(...) is called, as with Hilt, which makes the modules verbose.
- WorkManager.initialize is not called at startup (workManagerFactory() is not used). WorkManager still initializes on demand through Configuration.Provider.

## Full build of every module (contract 1.7)

- Result: skipped: the start's own full build did not run through (exit 1: Could not determine the dependencies of task ':app:produceFdroidAutomaticQaComposeMapping'. > Could not resolve all dependencies for configuration ':app:composeMappingProducerClasspath'. > Could not resolve org.jetbrains.kotlin:compose-group-mapping:2.3.20. Required by: project ':app' > No cached version of org.jetbrains.kotlin:compose-group-mapping:2.3.20 available for offline mode.); log /home/intentgen/runs/session-koin/lanes/intent.migration.hilt_to_koin_app/full-build/logs/x1795662940-da1f.log
- Modules built: `:`

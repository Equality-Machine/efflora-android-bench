import com.sun.jdi.Bootstrap;
import com.sun.jdi.ClassNotPreparedException;
import com.sun.jdi.ClassType;
import com.sun.jdi.IntegerValue;
import com.sun.jdi.Method;
import com.sun.jdi.ObjectReference;
import com.sun.jdi.PrimitiveValue;
import com.sun.jdi.ReferenceType;
import com.sun.jdi.StackFrame;
import com.sun.jdi.StringReference;
import com.sun.jdi.ThreadReference;
import com.sun.jdi.Value;
import com.sun.jdi.VirtualMachine;
import com.sun.jdi.VMDisconnectedException;
import com.sun.jdi.connect.AttachingConnector;
import com.sun.jdi.event.ClassPrepareEvent;
import com.sun.jdi.event.Event;
import com.sun.jdi.event.EventSet;
import com.sun.jdi.event.MethodEntryEvent;
import com.sun.jdi.event.VMDeathEvent;
import com.sun.jdi.event.VMDisconnectEvent;
import com.sun.jdi.request.ClassPrepareRequest;
import com.sun.jdi.request.EventRequest;
import com.sun.jdi.request.MethodEntryRequest;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.TimeUnit;

/** Static, unqualified proposal. Observes only public actual AndroidX load entry arguments. */
public final class PagingLoadEntryObserver {
  private static final String SOURCE = "androidx.paging.PagingSource";
  private static final String PARAMS = SOURCE + "$LoadParams";
  private static final String CONTINUATION = "kotlin.coroutines.Continuation";
  private final VirtualMachine vm;
  private final Path output;
  private final String caseLabel;
  private final Set<String> installed = new HashSet<>();
  private final List<EventRequest> ownedRequests = new ArrayList<>();
  private long requests;
  private int maximumLoadSize;

  private PagingLoadEntryObserver(VirtualMachine vm, Path output, String caseLabel) {
    this.vm = vm;
    this.output = output;
    this.caseLabel = caseLabel;
  }

  private static String json(String value) {
    if (value == null) return "null";
    StringBuilder result = new StringBuilder("\"");
    for (int i = 0; i < value.length(); i++) {
      char c = value.charAt(i);
      switch (c) {
        case '\\': result.append("\\\\"); break;
        case '"': result.append("\\\""); break;
        case '\n': result.append("\\n"); break;
        case '\r': result.append("\\r"); break;
        case '\t': result.append("\\t"); break;
        default:
          if (c < 32) result.append(String.format("\\u%04x", (int) c));
          else result.append(c);
      }
    }
    return result.append('"').toString();
  }

  private void append(String name, String data) throws Exception {
    Files.writeString(output.resolve(name), data + "\n",
      java.nio.file.StandardOpenOption.CREATE, java.nio.file.StandardOpenOption.APPEND);
  }

  private static boolean descendsFrom(ReferenceType type, String ancestor) {
    if (!(type instanceof ClassType)) return false;
    for (ClassType current = (ClassType) type; current != null; current = current.superclass()) {
      if (current.name().equals(ancestor)) return true;
    }
    return false;
  }

  private static boolean actualLoadMethod(Method method) {
    return method.isPublic() && !method.isStatic() && method.name().equals("load") &&
      method.argumentTypeNames().equals(List.of(PARAMS, CONTINUATION));
  }

  private void install(ReferenceType type) throws Exception {
    if (!type.isPrepared()) return;
    try {
      if (type.name().equals(SOURCE) || !descendsFrom(type, SOURCE)) return;
      // Install on each dynamically discovered declaring ancestor as well as the concrete subtype.
      // No candidate class name, constructor, factory, or field is prescribed.
      for (Method method : type.allMethods()) {
        if (!actualLoadMethod(method) || method.isAbstract()) continue;
        ReferenceType declaring = method.declaringType();
        if (!installed.add(declaring.name())) continue;
        MethodEntryRequest entry = vm.eventRequestManager().createMethodEntryRequest();
        entry.addClassFilter(declaring);
        entry.setSuspendPolicy(EventRequest.SUSPEND_EVENT_THREAD);
        ownedRequests.add(entry);
        entry.enable();
        append("discovered-types.jsonl", "{\"actual_source_type\":" + json(type.name()) +
          ",\"actual_load_declaring_type\":" + json(declaring.name()) + "}");
      }
    } catch (ClassNotPreparedException unavailable) {
      append("adaptation.jsonl", "{\"status\":\"INFRA_OR_ADAPTATION\",\"reason\":\"Class metadata not prepared\",\"type\":" + json(type.name()) + "}");
    }
  }

  private static Method frameworkGetter(ObjectReference params, String name) {
    return params.referenceType().allMethods().stream()
      .filter(method -> method.name().equals(name) && method.isPublic() && !method.isStatic() &&
        !method.isAbstract() && method.argumentTypeNames().isEmpty() &&
        method.declaringType().name().startsWith(PARAMS))
      .findFirst().orElseThrow(() -> new IllegalStateException("INFRA_ERROR: public AndroidX getter requires adaptation: " + name));
  }

  private static String keyDescriptor(Value key) {
    if (key == null) return "{\"kind\":\"null\"}";
    if (key instanceof StringReference) {
      return "{\"kind\":\"String\",\"value\":" + json(((StringReference) key).value()) + "}";
    }
    if (key instanceof PrimitiveValue) {
      // PrimitiveValue.toString formats the debugger-side mirror; it invokes no target method.
      return "{\"kind\":\"primitive\",\"type\":" + json(key.type().name()) + ",\"value\":" + json(key.toString()) + "}";
    }
    ObjectReference object = (ObjectReference) key;
    // Even boxed keys remain type/ID only. Never call arbitrary candidate key toString/getters.
    return "{\"kind\":\"object_descriptor\",\"type\":" + json(object.referenceType().name()) +
      ",\"object_id\":" + object.uniqueID() + "}";
  }

  private void observe(MethodEntryEvent event) throws Exception {
    if (!actualLoadMethod(event.method())) return;
    ThreadReference thread = event.thread();
    StackFrame frame = thread.frame(0);
    ObjectReference source = frame.thisObject();
    if (source == null || !descendsFrom(source.referenceType(), SOURCE)) return;
    List<Value> arguments = frame.getArgumentValues();
    if (arguments.size() != 2 || !(arguments.get(0) instanceof ObjectReference)) {
      throw new IllegalStateException("INFRA_ERROR: public load argument mirror requires adaptation");
    }
    ObjectReference params = (ObjectReference) arguments.get(0);
    if (!descendsFrom(params.referenceType(), PARAMS)) {
      throw new IllegalStateException("INFRA_ERROR: actual load parameter is not AndroidX LoadParams");
    }
    // Capture public stack metadata before invokeMethod invalidates the suspended StackFrame.
    StringBuilder stack = new StringBuilder("[");
    for (StackFrame caller : thread.frames()) {
      Method method = caller.location().method();
      if (!method.isPublic()) continue;
      if (stack.length() > 1) stack.append(',');
      stack.append(json(method.declaringType().name() + "." + method.name() + method.signature()));
    }
    stack.append(']');
    long entryObservedNanos = System.nanoTime();
    String entryObservedUtc = Instant.now().toString();
    Value size = params.invokeMethod(thread, frameworkGetter(params, "getLoadSize"), List.of(), ObjectReference.INVOKE_SINGLE_THREADED);
    Value key = params.invokeMethod(thread, frameworkGetter(params, "getKey"), List.of(), ObjectReference.INVOKE_SINGLE_THREADED);
    if (!(size instanceof IntegerValue) || ((IntegerValue) size).value() <= 0) {
      throw new IllegalStateException("INFRA_ERROR: actual AndroidX public load size unavailable");
    }
    int loadSize = ((IntegerValue) size).value();
    requests++;
    maximumLoadSize = Math.max(maximumLoadSize, loadSize);
    append("actual-load-entries.jsonl", "{\"case\":" + json(caseLabel) + ",\"entry_index\":" + requests +
      ",\"source_type\":" + json(source.referenceType().name()) + ",\"source_object_id\":" + source.uniqueID() +
      ",\"params_type\":" + json(params.referenceType().name()) + ",\"params_object_id\":" + params.uniqueID() +
      ",\"load_size\":" + loadSize + ",\"key\":" + keyDescriptor(key) +
      ",\"jdi_thread_id\":" + thread.uniqueID() + ",\"controller_monotonic_nanos\":" + entryObservedNanos +
      ",\"controller_utc\":" + json(entryObservedUtc) + ",\"public_stack\":" + stack +
      ",\"native_sql_correlation\":\"UNASSOCIATED_REQUIRES_SCOPE_REVIEW\"}");
  }

  private void run(long durationSeconds) throws Exception {
    vm.suspend();
    try {
      ClassPrepareRequest prepare = vm.eventRequestManager().createClassPrepareRequest();
      prepare.setSuspendPolicy(EventRequest.SUSPEND_EVENT_THREAD);
      ownedRequests.add(prepare);
      prepare.enable();
      for (ReferenceType type : vm.allClasses()) install(type);
      Files.writeString(output.resolve("observer-ready"), "true\n");
    } finally { vm.resume(); }
    long deadline = System.nanoTime() + TimeUnit.SECONDS.toNanos(durationSeconds);
    while (System.nanoTime() < deadline && !Files.exists(output.resolve("stop-observation"))) {
      EventSet events = vm.eventQueue().remove(250);
      if (events == null) continue;
      boolean disconnected = false;
      try {
        for (Event event : events) {
          if (event instanceof VMDeathEvent || event instanceof VMDisconnectEvent) { disconnected = true; break; }
          if (event instanceof ClassPrepareEvent) install(((ClassPrepareEvent) event).referenceType());
          if (event instanceof MethodEntryEvent) observe((MethodEntryEvent) event);
        }
      } finally {
        try { events.resume(); } catch (VMDisconnectedException ignored) { disconnected = true; }
      }
      if (disconnected) break;
    }
    Files.writeString(output.resolve("observation-summary.json"), "{\"case\":" + json(caseLabel) +
      ",\"actual_entry_count\":" + requests + ",\"max_actual_load_size\":" + maximumLoadSize +
      ",\"qualification\":\"OBSERVATIONS_ONLY_NO_PER_QUERY_CAUSAL_BINDING\"}\n");
  }

  public static void main(String[] args) throws Throwable {
    if (args.length != 4) throw new IllegalArgumentException("port output-directory case-label max-window-seconds");
    Path output = Path.of(args[1]);
    Files.createDirectories(output);
    AttachingConnector connector = Bootstrap.virtualMachineManager().attachingConnectors().stream()
      .filter(item -> item.name().equals("com.sun.jdi.SocketAttach")).findFirst().orElseThrow();
    var options = connector.defaultArguments();
    options.get("hostname").setValue("127.0.0.1");
    options.get("port").setValue(args[0]);
    options.get("timeout").setValue("30000");
    VirtualMachine vm = connector.attach(options);
    PagingLoadEntryObserver observer = new PagingLoadEntryObserver(vm, output, args[2]);
    Throwable primary = null;
    try { observer.run(Long.parseLong(args[3])); }
    catch (Throwable failure) {
      primary = failure;
      Files.writeString(output.resolve("observer-error.txt"), "INFRA_OR_ADAPTATION: " + failure.getClass().getName() + ": " + failure.getMessage() + "\n");
      throw failure;
    } finally {
      Throwable cleanup = null;
      for (EventRequest request : observer.ownedRequests) {
        try { request.disable(); } catch (VMDisconnectedException ignored) {} catch (Throwable failure) { cleanup = failure; }
      }
      try { vm.resume(); } catch (VMDisconnectedException ignored) {} catch (Throwable failure) { cleanup = failure; }
      boolean disposed = false;
      try { vm.dispose(); disposed = true; } catch (VMDisconnectedException ignored) { disposed = true; } catch (Throwable failure) { cleanup = failure; }
      if (disposed) Files.writeString(output.resolve("debugger-disposed"), "true\n");
      if (cleanup != null) {
        if (primary != null) primary.addSuppressed(cleanup);
        else throw cleanup;
      }
    }
  }
}

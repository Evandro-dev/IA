type Unsubscribe = () => void;

export type StoreListener<T> = (nextState: Readonly<T>, previousState: Readonly<T>) => void;

export interface MemoryStore<T extends object> {
  get(this: void): Readonly<T>;
  set(nextState: T): void;
  patch(patch: Partial<T>): void;
  update(updater: (current: Readonly<T>) => T): void;
  subscribe(this: void, listener: StoreListener<T>): Unsubscribe;
}

export function createMemoryStore<T extends object>(initialState: T): MemoryStore<T> {
  let state = freezeState(initialState);
  const listeners = new Set<StoreListener<T>>();

  function emit(previousState: Readonly<T>): void {
    for (const listener of listeners) listener(state, previousState);
  }

  return {
    get: () => state,
    set(nextState) {
      const previousState = state;
      state = freezeState(nextState);
      emit(previousState);
    },
    patch(patch) {
      const previousState = state;
      state = freezeState({ ...state, ...patch });
      emit(previousState);
    },
    update(updater) {
      const previousState = state;
      state = freezeState(updater(state));
      emit(previousState);
    },
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}

function freezeState<T extends object>(state: T): Readonly<T> {
  return Object.freeze({ ...state });
}

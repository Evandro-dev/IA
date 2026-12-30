import { accessOptions } from './contracts';
import { useResource } from '@shared/hooks/useResource';

export function useAccessOptions() {
  return useResource('/auth/options', accessOptions);
}
export function useOptions() {
  return useAccessOptions().value;
}

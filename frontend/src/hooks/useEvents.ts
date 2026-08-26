import { useQuery } from '@tanstack/react-query';
import { getLatestEvents } from '../services/api.ts';

export const useEvents = (limit: number = 20) => {
  return useQuery({
    queryKey: ['events', limit],
    queryFn: () => getLatestEvents(limit),
    refetchInterval: 10000, // Обновляем каждые 10 секунд
  });
};

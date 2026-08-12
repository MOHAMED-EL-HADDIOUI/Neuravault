/**
 * Search metrics API client functions.
 */

export interface SearchMetrics {
  total_searches: number;
  searches_with_clicks: number;
  ctr: number;
  mrr: number;
  precision_at_3: number;
  precision_at_5: number;
  avg_dwell_time: number;
  period_days: number;
}

export async function getSearchMetrics(
  vaultId: string,
  timeWindowHours: number = 24
): Promise<SearchMetrics> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/metrics/search/${vaultId}?time_window_hours=${timeWindowHours}`,
    {
      headers: getAuthHeaders('GET'),
      credentials: 'include',
    }
  );
  return parseJsonResponse(response, 'Failed to fetch search metrics');
}

export async function getGlobalSearchMetrics(
  timeWindowHours: number = 24
): Promise<SearchMetrics> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/metrics/search/global?time_window_hours=${timeWindowHours}`,
    {
      headers: getAuthHeaders('GET'),
      credentials: 'include',
    }
  );
  return parseJsonResponse(response, 'Failed to fetch global search metrics');
}

export async function logSearchClick(
  metricId: string,
  documentId: string,
  position: number,
  score: number
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/metrics/search/${metricId}/click?document_id=${documentId}&position=${position}&score=${score}`,
    {
      method: 'POST',
      headers: getAuthHeaders('POST'),
      credentials: 'include',
    }
  );
  await parseJsonResponse(response, 'Failed to log search click');
}

export async function logDwellTime(
  metricId: string,
  dwellTimeSeconds: number
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/metrics/search/${metricId}/dwell?dwell_time_seconds=${dwellTimeSeconds}`,
    {
      method: 'POST',
      headers: getAuthHeaders('POST'),
      credentials: 'include',
    }
  );
  await parseJsonResponse(response, 'Failed to log dwell time');
}

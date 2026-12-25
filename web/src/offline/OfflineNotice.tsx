import { useReadModel } from "../useReadModel";
import { offlineNotice } from "./snapshot";

/** "Offline · showing data from 07:40": the cached now.json's time (TASK-0020). */
export function OfflineNotice() {
  const { data } = useReadModel("now.json");
  return (
    <p className="offline-notice" role="status">
      {offlineNotice(data?.generated_at, new Date())}
    </p>
  );
}

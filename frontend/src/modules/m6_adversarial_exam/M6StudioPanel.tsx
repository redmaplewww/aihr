// TRACE: M6-FN-01..04 / M6-DEMO-01..03 -> docs/modules/M6-adversarial-exam/functional.md
import { useEffect, useState } from "react";
import { ModuleDemoBar } from "../shared/ModuleDemoBar";

export function M6StudioPanel() {
  const [cartridges, setCartridges] = useState<Array<{ cartridge_id: string; title: string; duration_minutes: number; part1_title: string; part2_title: string; has_90s_diff_popup: boolean }>>([]);

  useEffect(() => {
    fetch("/api/m6/cartridges")
      .then((r) => r.json())
      .then((d) => setCartridges(d.cartridges || []))
      .catch(() => {});
  }, []);

  return (
    <section className="panel">
      <h2 className="panel-heading">
        <span>M6 18 分钟轻量实战笔试</span>
        <span className="status-tag mounted">无 90s 弹窗追问 · 温和基础防作弊</span>
      </h2>
      {cartridges.map((c) => (
        <div key={c.cartridge_id} className="cell-card">
          <div className="step-head">
            <span>{c.title}（{c.cartridge_id}）</span>
            <span className="status-tag pass">{c.duration_minutes} 分钟</span>
          </div>
          <div className="step-detail">{c.part1_title} ｜ {c.part2_title}</div>
          <div className="step-detail">交卷后弹窗追问：{c.has_90s_diff_popup ? "开启" : "已取消（直接完卷评分并回流 M5）"}</div>
        </div>
      ))}
      <ModuleDemoBar moduleId="M6" apiBase="/api/m6" />
    </section>
  );
}

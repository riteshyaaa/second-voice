import Link from "next/link";
import { Brand, Icon } from "./Brand";

export default function Footer({ workshopHref }: { workshopHref: string }) {
  return (
    <footer className="site-footer">
      <div className="frame footer-main">
        <Brand />
        <nav aria-label="Footer">
          <div className="footer-group">
            <h2>Explore</h2>
            <ul>
              <li><Link href="/?view=overview#how-it-works">How it works</Link></li>
              <li><Link href="/?view=overview#interactive-demo">Try the demo</Link></li>
            </ul>
          </div>
          <div className="footer-group">
            <h2>Tools</h2>
            <ul>
              <li><Link href={workshopHref}>Communicate</Link></li>
              <li><a href="/write">Write offline <Icon name="pen" /></a></li>
            </ul>
          </div>
          <div className="footer-group">
            <h2>Preferences</h2>
            <ul>
              <li><Link href="/settings">Accessibility settings</Link></li>
              <li><Link href="/calibration">Optional calibration</Link></li>
            </ul>
          </div>
        </nav>
      </div>
    </footer>
  );
}

import { Link } from "react-router";

import { useI18n } from "../i18n/I18nProvider";
import { Icon } from "../ui/Icon";

/** The page for an address that does not exist: it says so plainly and offers the way back. */
export function NotFoundPage() {
  const { t } = useI18n();
  return (
    <main className="nf" id="main">
      <p className="nf__code" aria-hidden="true">
        404
      </p>
      <h1 className="nf__title">{t("notFound.title")}</h1>
      <p className="nf__hint">{t("notFound.hint")}</p>
      <Link className="ui-btn nf__back" data-variant="primary" data-size="md" to="/">
        <Icon name="map" />
        <span>{t("notFound.back")}</span>
      </Link>
    </main>
  );
}

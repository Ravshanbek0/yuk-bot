import { useState } from "react";

import { useI18n } from "../../i18n/I18nProvider";
import { languages, type Lang } from "../../i18n/translate";
import { InterpretationPanel, type InterpretedField } from "../search/InterpretationPanel";
import { Button, IconButton } from "../../ui/Button";
import { Checkbox, FieldChip, SearchField, Select, TextField } from "../../ui/Field";
import { Segmented } from "../../ui/Segmented";
import { Pair, Section, Spec, States } from "./Specimen";

const noop = () => undefined;

function ButtonMatrix() {
  const { t } = useI18n();
  const variants = ["primary", "secondary", "ghost"] as const;
  const states = [
    ["rest", {}],
    ["hover", { force: "hover" }],
    ["focus", { force: "focus" }],
    ["pressed", { force: "pressed" }],
    ["disabled", { disabled: true }],
    ["loading", { loading: true }],
  ] as const;
  return (
    <div className="ds-table-wrap">
      <table className="ds-table">
        <thead>
          <tr>
            <th scope="col">Variant</th>
            {states.map(([name]) => (
              <th scope="col" key={name}>
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {variants.map((variant) => (
            <tr key={variant}>
              <th scope="row">{variant}</th>
              {states.map(([name, props]) => (
                <td key={name} style={{ padding: "10px 12px 10px 0" }}>
                  <Button variant={variant} {...props}>
                    {t("search.submit")}
                  </Button>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ControlsSection() {
  const { t, lang, setLang } = useI18n();
  const [pressed, setPressed] = useState(false);
  const [text, setText] = useState("12,5");
  const [query, setQuery] = useState("ertaga Fargʻonadan Toshkentga 10 tonna");
  const [checked, setChecked] = useState(true);
  const [sort, setSort] = useState("newest");
  const langOptions = languages.map((value) => ({ value, text: value.toUpperCase() }));

  return (
    <Section
      id="controls"
      title="Controls"
      lead="Every control in rest, hover, focus, pressed and disabled, and in loading, selected or invalid where that applies. Forced states are drawn with data-force so they can be shown without a pointer; the real states are the same CSS."
    >
      <Spec
        title="Button"
        note="Primary is the accent colour and darkens on hover. Secondary has an outlined edge and a hairline shadow. Ghost is for quiet actions on a busy surface. A loading button keeps its width and ignores clicks."
      >
        <ButtonMatrix />
        <States
          items={[
            ["small", <Button size="sm">{t("action.retry")}</Button>],
            ["icon at the start", <Button icon="refresh">{t("action.retry")}</Button>],
            [
              "icon at the end",
              <Button variant="primary" iconEnd="arrow">
                {t("load.contact")}
              </Button>,
            ],
            [
              "long label wraps",
              <div style={{ width: 200 }}>
                <Button variant="primary" wrap iconEnd="arrow">
                  Yuk egasi bilan bogʻlanish va narxni kelishib olish
                </Button>
              </div>,
            ],
          ]}
        />
      </Spec>

      <Spec
        title="Icon button"
        note="The accessible name is required: an icon has no visible text. A toggle shows pressed with a filled ground."
      >
        <States
          items={[
            ["rest", <IconButton icon="close" label={t("action.close")} />],
            ["hover", <IconButton icon="close" label={t("action.close")} force="hover" />],
            ["focus", <IconButton icon="close" label={t("action.close")} force="focus" />],
            ["pressed", <IconButton icon="close" label={t("action.close")} force="pressed" />],
            ["disabled", <IconButton icon="close" label={t("action.close")} disabled />],
            [
              "toggle (live)",
              <IconButton
                icon="moon"
                label={t("theme.toDark")}
                pressed={pressed}
                onClick={() => {
                  setPressed((value) => !value);
                }}
              />,
            ],
            ["toggle on", <IconButton icon="sun" label={t("theme.toLight")} pressed />],
            ["medium, boxed", <IconButton icon="plus" size="md" boxed label={t("map.zoomIn")} />],
          ]}
        />
      </Spec>

      <Spec
        title="Language switch"
        note="A radio group: arrow keys move and select, Home and End jump, and only the chosen option is in the tab order. This one is live and changes the language of the whole page."
      >
        <States
          items={[
            [
              "live",
              <Segmented
                label={t("lang.label")}
                options={langOptions}
                value={lang}
                onChange={(value: Lang) => {
                  setLang(value);
                }}
              />,
            ],
            [
              "hover on RU",
              <Segmented
                label={t("lang.label")}
                options={langOptions}
                value="uz"
                onChange={noop}
                forceHover="ru"
              />,
            ],
          ]}
        />
      </Spec>

      <Spec
        title="Text field"
        note="A filled box with a visible edge; focus draws the accent edge and a soft ring. Errors carry an icon and words, not only a colour. A unit sits after the value, so the number stays a number."
      >
        <States
          items={[
            [
              "rest",
              <TextField label={t("field.weight")} placeholder="0,0" unit={t("unit.ton")} />,
            ],
            [
              "hover",
              <TextField
                label={t("field.weight")}
                placeholder="0,0"
                unit={t("unit.ton")}
                force="hover"
              />,
            ],
            [
              "focus",
              <TextField
                label={t("field.weight")}
                placeholder="0,0"
                unit={t("unit.ton")}
                force="focus"
              />,
            ],
            [
              "filled (live)",
              <TextField
                label={t("field.weight")}
                value={text}
                unit={t("unit.ton")}
                inputMode="decimal"
                hint={t("field.weightHint")}
                onChange={(event) => {
                  setText(event.target.value);
                }}
              />,
            ],
            [
              "error",
              <TextField
                label={t("field.weight")}
                defaultValue="abc"
                unit={t("unit.ton")}
                error={t("field.errorNumber")}
              />,
            ],
            [
              "disabled",
              <TextField
                label={t("field.weight")}
                defaultValue="12,5"
                unit={t("unit.ton")}
                disabled
              />,
            ],
            [
              "read only",
              <TextField
                label={t("field.weight")}
                defaultValue="12,5"
                unit={t("unit.ton")}
                readOnly
              />,
            ],
          ]}
        />
      </Spec>

      <Spec
        title="Search field"
        note="The one large input of the product: a sentence goes in. While the sentence is interpreted the field shows a spinner and a status for assistive technology."
      >
        <States
          items={[
            [
              "idle",
              <SearchField
                label={t("search.label")}
                value=""
                placeholder={t("search.placeholder")}
                hint={t("search.hint")}
                shortcut="Ctrl K"
                clearLabel={t("search.clear")}
                busyLabel={t("search.interpreting")}
                onChange={noop}
                onSubmit={noop}
                onClear={noop}
              />,
              "wide",
            ],
            [
              "focus",
              <SearchField
                label={t("search.label")}
                value=""
                placeholder={t("search.placeholder")}
                shortcut="Ctrl K"
                clearLabel={t("search.clear")}
                busyLabel={t("search.interpreting")}
                force="focus"
                onChange={noop}
                onSubmit={noop}
                onClear={noop}
              />,
              "wide",
            ],
            [
              "typed (live)",
              <SearchField
                label={t("search.label")}
                value={query}
                placeholder={t("search.placeholder")}
                clearLabel={t("search.clear")}
                busyLabel={t("search.interpreting")}
                onChange={setQuery}
                onSubmit={noop}
                onClear={() => {
                  setQuery("");
                }}
              />,
              "wide",
            ],
            [
              "interpreting",
              <SearchField
                label={t("search.label")}
                value="ertaga Fargʻonadan Toshkentga 10 tonna"
                placeholder=""
                status="interpreting"
                clearLabel={t("search.clear")}
                busyLabel={t("search.interpreting")}
                onChange={noop}
                onSubmit={noop}
                onClear={noop}
              />,
              "wide",
            ],
            [
              "error",
              <SearchField
                label={t("search.label")}
                value="ertaga Fargʻonadan Toshkentga 10 tonna"
                placeholder=""
                status="error"
                hint={t("search.error")}
                clearLabel={t("search.clear")}
                busyLabel={t("search.interpreting")}
                onChange={noop}
                onSubmit={noop}
                onClear={noop}
              />,
              "wide",
            ],
            [
              "disabled",
              <SearchField
                label={t("search.label")}
                value=""
                placeholder={t("search.placeholder")}
                disabled
                clearLabel={t("search.clear")}
                busyLabel={t("search.interpreting")}
                onChange={noop}
                onSubmit={noop}
                onClear={noop}
              />,
              "wide",
            ],
          ]}
        />
      </Spec>

      <Spec
        title="Field chip"
        note="One filled-in line of the interpreted query. The whole sentence can be wrong in one place; a chip removes only that place."
      >
        <States
          items={[
            [
              "rest",
              <FieldChip
                label={t("field.origin")}
                value="Fargʻona"
                removeLabel={t("field.remove", { field: t("field.origin") })}
              />,
            ],
            [
              "hover",
              <FieldChip
                label={t("field.origin")}
                value="Fargʻona"
                force="hover"
                removeLabel={t("field.remove", { field: t("field.origin") })}
              />,
            ],
            [
              "remove: hover",
              <FieldChip
                label={t("field.origin")}
                value="Fargʻona"
                removeForce="hover"
                removeLabel={t("field.remove", { field: t("field.origin") })}
              />,
            ],
            [
              "remove: pressed",
              <FieldChip
                label={t("field.origin")}
                value="Fargʻona"
                removeForce="pressed"
                removeLabel={t("field.remove", { field: t("field.origin") })}
              />,
            ],
            [
              "remove: focus",
              <FieldChip
                label={t("field.origin")}
                value="Fargʻona"
                removeForce="focus"
                removeLabel={t("field.remove", { field: t("field.origin") })}
              />,
            ],
            [
              "editing",
              <FieldChip
                label={t("field.weight")}
                value="10 t"
                state="editing"
                removeLabel={t("field.remove", { field: t("field.weight") })}
              />,
            ],
            [
              "invalid",
              <FieldChip
                label={t("field.weight")}
                value="0 t"
                state="invalid"
                removeLabel={t("field.remove", { field: t("field.weight") })}
              />,
            ],
            [
              "disabled",
              <FieldChip
                label={t("field.pickup")}
                value="ertaga"
                state="disabled"
                removeLabel={t("field.remove", { field: t("field.pickup") })}
              />,
            ],
            [
              "long value",
              <div style={{ width: 150 }}>
                <FieldChip
                  label={t("field.destination")}
                  value="Qoraqalpogʻiston Respublikasi, Nukus"
                  removeLabel={t("field.remove", { field: t("field.destination") })}
                />
              </div>,
            ],
          ]}
        />
      </Spec>

      <Spec title="Select and checkbox">
        <States
          items={[
            [
              "select rest (live)",
              <Select
                label={t("list.sort")}
                value={sort}
                onChange={(event) => {
                  setSort(event.target.value);
                }}
                options={[
                  { value: "newest", text: t("list.sort.newest") },
                  { value: "weight", text: t("list.sort.weight") },
                  { value: "price", text: t("list.sort.price") },
                ]}
              />,
            ],
            [
              "select: hover",
              <Select
                label={t("list.sort")}
                force="hover"
                defaultValue="newest"
                options={[{ value: "newest", text: t("list.sort.newest") }]}
              />,
            ],
            [
              "select: focus",
              <Select
                label={t("list.sort")}
                force="focus"
                defaultValue="newest"
                options={[{ value: "newest", text: t("list.sort.newest") }]}
              />,
            ],
            [
              "select: disabled",
              <Select
                label={t("list.sort")}
                disabled
                defaultValue="newest"
                options={[{ value: "newest", text: t("list.sort.newest") }]}
              />,
            ],
            [
              "checkbox (live)",
              <Checkbox
                checked={checked}
                onChange={(event) => {
                  setChecked(event.target.checked);
                }}
              >
                {t("cargo.fruit_vegetables")}
              </Checkbox>,
            ],
            [
              "checkbox: unchecked",
              <Checkbox defaultChecked={false}>{t("cargo.cement")}</Checkbox>,
            ],
            [
              "checkbox: hover",
              <Checkbox force="hover" defaultChecked={false}>
                {t("cargo.cement")}
              </Checkbox>,
            ],
            [
              "checkbox: focus",
              <Checkbox force="focus" defaultChecked>
                {t("cargo.cement")}
              </Checkbox>,
            ],
            [
              "checkbox: indeterminate",
              <Checkbox indeterminate readOnly>
                {t("cargo.metal")}
              </Checkbox>,
            ],
            ["checkbox: disabled", <Checkbox disabled>{t("cargo.fuel")}</Checkbox>],
            [
              "checkbox: disabled, checked",
              <Checkbox disabled defaultChecked>
                {t("cargo.fuel")}
              </Checkbox>,
            ],
          ]}
        />
      </Spec>

      <Spec
        title="Interpretation panel"
        note="What the search understood, as a filled-in form. The three notices are real: a partial reading falls back to keywords, an error points to the filters, and a rate limit says when to retry."
      >
        <PanelStates />
      </Spec>
    </Section>
  );
}

function PanelStates() {
  const { t } = useI18n();
  const fields: InterpretedField[] = [
    { id: "origin", label: t("field.origin"), value: "Fargʻona" },
    { id: "destination", label: t("field.destination"), value: "Toshkent" },
    { id: "weight", label: t("field.weight"), value: t("field.weightFrom", { value: 10 }) },
    { id: "pickup", label: t("field.pickup"), value: t("load.pickup.tomorrow") },
  ];
  const [shown, setShown] = useState(fields.map((f) => f.id));
  const visible = fields.filter((field) => shown.includes(field.id));
  return (
    <Pair>
      <div className="ds-states">
        <div className="ds-state" data-full="true">
          <InterpretationPanel
            fields={visible}
            found={visible.length === 0 ? 120 : 3 + visible.length}
            onRemove={(id) => {
              setShown((current) => current.filter((value) => value !== id));
            }}
          />
          <p className="ds-caption">interpreted (live: remove a field)</p>
        </div>
        <div className="ds-state" data-full="true">
          <InterpretationPanel fields={fields.slice(0, 2)} found={null} onRemove={noop} />
          <p className="ds-caption">searching</p>
        </div>
        <div className="ds-state" data-full="true">
          <InterpretationPanel
            fields={fields.slice(0, 1)}
            found={18}
            notice="fallback"
            onRemove={noop}
          />
          <p className="ds-caption">partial reading: keyword fallback</p>
        </div>
        <div className="ds-state" data-full="true">
          <InterpretationPanel fields={[]} found={null} notice="error" onRemove={noop} />
          <p className="ds-caption">model unavailable</p>
        </div>
        <div className="ds-state" data-full="true">
          <InterpretationPanel fields={[]} found={null} notice="rateLimited" onRemove={noop} />
          <p className="ds-caption">rate limited</p>
        </div>
      </div>
    </Pair>
  );
}

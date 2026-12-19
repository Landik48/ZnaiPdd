import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from '../../shared/api'
import { Link } from '../../shared/navigation'
import { useSession } from '../../shared/state'
import { Feedback, Field, FieldErrors } from '../../shared/ui'

const endpoint = 'teacher-applications/'
type ApplicationState = { account: Record<string, string>; available_at: string | null; missing_fields: string[] }

function ApplicationForm() {
  const [state, setState] = useState<ApplicationState>()
  const [revision, setRevision] = useState(0)
  const [error, setError] = useState<unknown>()
  const [busy, setBusy] = useState(false)
  const [sent, setSent] = useState(false)
  const [kind, setKind] = useState('teacher')
  const organization = kind === 'organization'

  useEffect(() => {
    const controller = new AbortController()
    setError(undefined)
    api<ApplicationState>(endpoint, { signal: controller.signal }).then(setState).catch(reason => {
      if (!controller.signal.aborted) setError(reason)
    })
    return () => controller.abort()
  }, [revision])

  const available = state?.available_at
  useEffect(() => {
    if (!available) return
    const timeout = window.setTimeout(() => {
      setRevision(value => value + 1)
      setSent(false)
    }, Math.max(1000, Date.parse(available) - Date.now()))
    return () => window.clearTimeout(timeout)
  }, [available, revision])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || !state) return
    const data = new FormData(event.currentTarget)
    setError(undefined)
    const photo = data.get('photo')
    if (photo instanceof File && photo.size > 5 * 1024 * 1024) {
      setError(new ApiError(400, { photo: 'Размер фото должен быть не больше 5 МБ.' }))
      return
    }
    setBusy(true)
    try {
      const result = await api<{ available_at: string }>(endpoint, { method: 'POST', data })
      setState({ ...state, ...result })
      setSent(true)
    } catch (reason) {
      if (reason instanceof ApiError && typeof reason.fields.available_at === 'string') {
        setState({ ...state, available_at: reason.fields.available_at })
      } else if (reason instanceof ApiError && Array.isArray(reason.fields.missing_fields)) {
        setState({ ...state, missing_fields: reason.fields.missing_fields })
      } else setError(reason)
    } finally {
      setBusy(false)
    }
  }

  if (!state) return error ? <><Feedback error={error} /><button className="button button-light" onClick={() => setRevision(v => v + 1)}>Попробовать ещё раз</button></> : <p role="status">Загружаем данные аккаунта…</p>
  if (available) return <p role="status">{sent ? 'Заявка отправлена.' : 'Вы уже подали заявку.'} Следующую можно подать {new Date(available).toLocaleString('ru-RU')}.</p>

  if (state.missing_fields.length) return <p role="status">
    Для подачи заявки заполните поля в профиле: {state.missing_fields.join(', ')}.{' '}
    <Link className="text-link" to="/profile/edit/">Заполнить профиль</Link>
  </p>

  return <form className="teacher-application" onSubmit={submit}>
    <label className="field">Тип заявки
      <select name="kind" value={kind} disabled={busy} onChange={event => { setKind(event.target.value); setError(undefined) }}>
        <option value="teacher">Стать преподавателем</option>
        <option value="organization">Добавить организацию</option>
      </select>
    </label>
    {!organization && <fieldset><legend>Данные аккаунта</legend><dl>
      {Object.entries(state.account).map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value || '—'}</dd></div>)}
    </dl></fieldset>}
    <Field name="photo" label="Подтверждение места работы (справка с места работы, трудовая книжка, выписка из приказа назначения на должность) · JPEG, PNG или WebP, до 5 МБ" type="file" accept="image/jpeg,image/png,image/webp" required error={error} />
    {organization ? <>
      <Field name="organization_name" label="Полное название организации" required maxLength={500} error={error} />
      <Field name="legal_address" label="Юридический адрес" required maxLength={1000} error={error} />
      <Field name="inn" label="ИНН" inputMode="numeric" pattern="([0-9]{10}|[0-9]{12})" title="10 или 12 цифр" required maxLength={12} error={error} />
      <Field name="contact" label="Контактный телефон" type="tel" autoComplete="tel" required maxLength={40} error={error} />
      <Field name="website" label="Ссылка на веб-ресурс (необязательно)" type="url" placeholder="https://example.ru" maxLength={500} error={error} />
    </> : <>
      <Field name="contact" label="Как с вами связаться?" placeholder="Введите телефон, email или контакт в мессенджере" required maxLength={300} error={error} />
      <label className="field">Примечание (необязательно)
        <textarea name="notes" maxLength={3000} rows={3} /><FieldErrors error={error} name="notes" />
      </label>
    </>}
    <Feedback error={error} />
    <button className="button" disabled={busy}>{busy ? 'Отправляем…' : 'Отправить заявку'}</button>
  </form>
}

export function TeacherApplicationPanel() {
  const { user, error, refresh } = useSession()
  const [open, setOpen] = useState(window.location.hash === '#teacher-contact')
  const [started, setStarted] = useState(open)
  return <section className="panel" id="teacher-contact" aria-labelledby="teacher-contact-title">
    <h2 id="teacher-contact-title">Стать преподавателем или добавить организацию</h2>
    <p>Выберите тип заявки и укажите, как с вами связаться. С одного аккаунта можно подать одну заявку за трое суток.</p>
    <button type="button" className="button button-light" aria-expanded={open} aria-controls="teacher-application-body"
      onClick={() => { setStarted(true); setOpen(!open) }}>{open ? 'Свернуть форму' : 'Подать заявку'}</button>
    <div id="teacher-application-body" hidden={!open}>
      {started && (user ? <ApplicationForm key={user.id} /> : user === null
        ? <p><Link className="text-link" to="/login/" state={{ next: '/#teacher-contact' }}>Войдите в аккаунт, чтобы подать заявку</Link></p>
        : error ? <><Feedback error={error} /><button className="button button-light" onClick={refresh}>Проверить вход ещё раз</button></> : <p role="status">Проверяем вход…</p>)}
    </div>
  </section>
}

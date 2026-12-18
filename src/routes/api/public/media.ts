import { createFileRoute } from '@tanstack/react-router'
import { createClient } from '@supabase/supabase-js'
import { z } from 'zod'
import type { Database } from '@/integrations/supabase/types'

const pathSchema = z.string().min(1).max(512).refine(
  (path) => !path.startsWith('/') && !path.includes('..') && !path.includes('\\'),
)

export const Route = createFileRoute('/api/public/media')({
  server: {
    handlers: {
      GET: async ({ request }) => {
        const parsed = pathSchema.safeParse(new URL(request.url).searchParams.get('path'))
        const headers = { 'Cache-Control': 'no-store' }
        if (!parsed.success) return Response.json({ error: 'invalid_path' }, { status: 400, headers })
        try {
          const url = process.env['SUPABASE_URL']
          const key = process.env['SUPABASE_PUBLISHABLE_KEY'] || process.env['SUPABASE_ANON_KEY']
          if (!url || !key) throw new Error('Media configuration unavailable')
          // Publication checks run as an anonymous visitor, with row-level protection.
          const publicClient = createClient<Database>(url, key, {
            auth: { persistSession: false, autoRefreshToken: false },
            global: { fetch: (input, init) => {
              const h = new Headers(init?.headers)
              if (key.startsWith('sb_') && h.get('Authorization') === `Bearer ${key}`) h.delete('Authorization')
              h.set('apikey', key)
              return fetch(input, { ...init, headers: h })
            } },
          })
          const path = parsed.data
          const results = await Promise.all([
            publicClient.from('articles').select('id').eq('published', true).eq('image_url', path).limit(1),
            publicClient.from('page_sections').select('id').eq('published', true).eq('image_url', path).limit(1),
            publicClient.from('successes').select('id').eq('image_url', path).limit(1),
          ])
          if (results.some((result) => result.error)) throw new Error('Publication check failed')
          if (!results.some((result) => result.data?.length)) {
            return Response.json({ error: 'not_found' }, { status: 404, headers })
          }
          // Only the exact file already approved by public content can be signed.
          const { supabaseAdmin } = await import('@/integrations/supabase/client.server')
          const { data, error } = await supabaseAdmin.storage.from('site-media').createSignedUrl(path, 300)
          if (error || !data) return Response.json({ error: 'not_found' }, { status: 404, headers })
          return Response.json({ url: data.signedUrl }, { headers })
        } catch {
          return Response.json({ error: 'unavailable' }, { status: 503, headers })
        }
      },
    },
  },
})
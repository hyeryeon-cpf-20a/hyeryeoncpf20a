-- 배경음악: media 버킷에 음악 파일(mp3, m4a, aac)도 올릴 수 있게 허용합니다.
update storage.buckets
set allowed_mime_types = array[
      'image/jpeg', 'image/png', 'image/webp', 'image/gif',
      'audio/mpeg', 'audio/mp3', 'audio/mp4', 'audio/x-m4a', 'audio/m4a', 'audio/aac'
    ],
    file_size_limit = 15728640
where id = 'media';

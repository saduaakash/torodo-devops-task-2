# Task 2: Reproducible Release Build

1. I compared two release files, Upload 1 and Upload 2, of version 2.14.0.
2. Upload 2 is running in production because all 31 file hashes match the production server.
3. Upload 1 had 28 different file hashes.
4. I ran the build command twice and found that the SHA-256 hashes were different.
5. I investigated the build.py file and found that the built_at field used the current date and time.
6. I replaced the changing timestamp with a fixed release timestamp from the release date.
7. I verified BUILD-INFO.json and confirmed that the timestamp was fixed.
8. This task helped me understand SHA-256 verification and why reproducible software builds are important.
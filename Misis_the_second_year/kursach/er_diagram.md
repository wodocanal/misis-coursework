
```mermaid
erDiagram
    UNIVERSITIES ||--o{ USERS : registers
    UNIVERSITIES ||--o{ COURSES : has
    UNIVERSITIES ||--o{ TEACHERS : employs
    UNIVERSITIES ||--o{ SUBJECTS : teaches

    COURSES ||--o{ GROUPS : contains
    USERS ||--o{ GROUP_MEMBERS : joins
    GROUPS ||--o{ GROUP_MEMBERS : includes

    COURSES ||--o{ COURSE_SUBJECTS : studies
    SUBJECTS ||--o{ COURSE_SUBJECTS : included_in

    USERS ||--o{ MATERIALS : uploads
    SUBJECTS ||--o{ MATERIALS : categorizes
    TEACHERS o|--o{ MATERIALS : relates_to

    MATERIALS ||--|{ MATERIAL_FILES : contains
    MATERIALS ||--o| MATERIAL_ACCESS : has
    UNIVERSITIES o|--o{ MATERIAL_ACCESS : targets
    COURSES o|--o{ MATERIAL_ACCESS : targets
    GROUPS o|--o{ MATERIAL_ACCESS : targets

    USERS ||--o{ COMMENTS : writes
    MATERIALS ||--o{ COMMENTS : receives

    UNIVERSITIES {
        int university_id PK
        string name
        string city
        string description
    }

    USERS {
        int user_id PK
        int university_id FK
        string username
        string email
        string password_hash
        string first_name
        string last_name
        datetime created_at
    }

    COURSES {
        int course_id PK
        int university_id FK
        string name
        string description
    }

    GROUPS {
        int group_id PK
        int course_id FK
        string name
        datetime created_at
    }

    GROUP_MEMBERS {
        int membership_id PK
        int group_id FK
        int user_id FK
        datetime joined_at
    }

    SUBJECTS {
        int subject_id PK
        int university_id FK
        string name
        string description
    }

    TEACHERS {
        int teacher_id PK
        int university_id FK
        string first_name
        string last_name
    }

    COURSE_SUBJECTS {
        int id PK
        int course_id FK
        int subject_id FK
    }

    MATERIALS {
        int material_id PK
        int user_id FK
        int subject_id FK
        int teacher_id FK
        string title
        string description
        datetime created_at
    }

    MATERIAL_FILES {
        int file_id PK
        int material_id FK
        string file_name
        string file_url
        string file_type
        int file_size
    }

    MATERIAL_ACCESS {
        int access_id PK
        int material_id FK
        string scope_type
        int university_id FK
        int course_id FK
        int group_id FK
    }

    COMMENTS {
        int comment_id PK
        int material_id FK
        int user_id FK
        string content
        datetime created_at
    }
```

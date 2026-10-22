from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_company_access
from ..models import AuditLog, Company, User
from ..schemas import LoginRequest, SelectCompanyRequest, TokenResponse
from ..security import create_access_token, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


def _token_for(user: User) -> TokenResponse:
    token = create_access_token(
        user_id=user.id,
        role=user.role.value,
        company_id=user.company_id,
        login=user.login,
    )
    return TokenResponse(
        access_token=token,
        user_id=user.id,
        login=user.login,
        role=user.role.value,
        company_id=user.company_id,
        display_name=user.display_name,
    )


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.login == body.login).one_or_none()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный логин или пароль")
    db.add(AuditLog(user_id=user.id, action="login", resource=user.login))
    db.commit()
    return _token_for(user)


@router.get("/me", response_model=TokenResponse)
def me(user: User = Depends(get_current_user)):
    return _token_for(user)


@router.post("/select-company", response_model=TokenResponse)
def select_company(
    body: SelectCompanyRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    require_company_access(body.company_id, user)
    company = db.get(Company, body.company_id)
    if company is None:
        raise HTTPException(status_code=404, detail="Компания не найдена")
    user.company_id = company.id
    db.add(AuditLog(user_id=user.id, action="select_company", resource=company.id))
    db.commit()
    db.refresh(user)
    return _token_for(user)

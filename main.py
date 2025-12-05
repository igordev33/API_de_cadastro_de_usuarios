#Você deverá criar uma API REST que gerencie usuários de um sistema. Cada usuário possui dados básicos e só pode ser cadastrado uma única vez com o mesmo e-mail.
from typing import Optional
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy import Boolean, Column, Integer, String, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

app = FastAPI()

DATABASE_URL = "sqlite:///./meu_banco.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # use com cuidado; necessário para uvicorn
    echo=False,  # True para ver SQL gerado (útil em dev)
)


SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base = declarative_base()

#Crie uma tabela usuarios com os campos: id, nome, email, idade, ativo
class UsuarioDB(Base):
    __tablename__ = "usuarios"
    id = Column("id", Integer, primary_key=True, autoincrement=True, index=True, nullable=False)
    nome = Column("nome", String, nullable=False)
    email = Column("email", String, unique=True, index=True, nullable=False)
    idade = Column("idade", Integer, nullable=False)
    ativo = Column("ativo", Boolean, nullable=False, default=True)

class Usuario(BaseModel):
    nome: str
    email: str
    idade: int
    ativo: Optional[bool] = True


Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


#POST - CRIAR USUARIO
#Não permitir dois usuários com o mesmo email
#Validar idade mínima de 12 anos
#Não permitir nome vazio
@app.post("/criar_usuario", status_code=201)
def criar_usuario(usuario: Usuario, db: Session = Depends(get_db)):
    usuario_existente = db.query(UsuarioDB).filter(UsuarioDB.email == usuario.email).first()

    if usuario_existente:
        raise HTTPException(status_code=400, detail="Já existe um usuário cadastrado com esse e-mail!")
    
    if usuario.idade < 12:
        raise HTTPException(status_code=400, detail="Usuário não pode ter idade menor que 12 anos!")
    
    if not usuario.nome:
        raise HTTPException(status_code=400, detail="Usuário não pode ter nome vazio!")
    
    novo_usuario = UsuarioDB(nome=usuario.nome, email=usuario.email, idade=usuario.idade, ativo=usuario.ativo)
    
    db.add(novo_usuario)
    db.commit()
    db.refresh(novo_usuario)

    return {"message": "Usuário cadastrado com sucesso!"}

#GET - LISTAR TODOS
@app.get("/buscar_usuario")
def buscar_usuario(db: Session = Depends(get_db), page: int = 1, limit: int = 10):
    
    if page < 1 or limit < 1:
        raise HTTPException(status_code=400, detail="Page ou Limit não podem ser menor que 1")
    
    offset = (page - 1) * limit

    usuarios = db.query(UsuarioDB).limit(limit).offset(offset).all()

    total = db.query(UsuarioDB).count()
    
    return {
        "pagina": page,
        "limite": limit,
        "total": total,
        "usuarios": [{"id": usuario.id, "nome": usuario.nome, "email": usuario.email, "idade": usuario.idade, "ativo": usuario.ativo} for usuario in usuarios]
    }

#GET - LISTAR POR ID
#Retornar erro 404 se o usuário não existir
@app.get("/buscar_usuario/{id}")
def buscar_usuario_por_id(id: int, db: Session = Depends(get_db)):
    usuario = db.query(UsuarioDB).filter(UsuarioDB.id == id).first()

    if not usuario:
        raise HTTPException(status_code=404, detail="Não foi possível encontrar usuário cadastrado com esse id!")
    
    return {"id": usuario.id, "nome": usuario.nome, "email": usuario.email, "idade": usuario.idade, "ativo": usuario.ativo}

#Criar rota /usuarios/ativos
@app.get("/usuarios/ativo")
def buscar_usuarios_ativos(db: Session = Depends(get_db), page: int = 1, limit: int = 10):
    offset = (page - 1) * limit

    usuarios_ativos = db.query(UsuarioDB).filter(UsuarioDB.ativo == True).limit(limit).offset(offset).all()
    total = db.query(UsuarioDB).filter(UsuarioDB.ativo == True).count()
    
    return {
        "pagina": page,
        "limite": limit,
        "total": total,
        "usuarios": [{"id": usuario.id, "nome": usuario.nome, "email": usuario.email, "idade": usuario.idade, "ativo": usuario.ativo} for usuario in usuarios_ativos]
    }

#PUT - ATUALIZAR USUARIO
#Retornar erro 404 se o usuário não existir
@app.put("/atualizar_usuario/{id}", status_code=200)
def atualizar_usuario(id: int, usuario: Usuario, db: Session = Depends(get_db)):
    usuario_existente = db.query(UsuarioDB).filter(UsuarioDB.id == id).first()

    email_em_uso = db.query(UsuarioDB).filter(UsuarioDB.email == usuario.email, UsuarioDB.id != id).first()

    if email_em_uso:
        raise HTTPException(status_code=400, detail="Esse e-mail já está em uso por outro usuário.")

    if not usuario_existente:
        raise HTTPException(status_code=404, detail="Não foi possível encontrar usuário cadastrado com esse id!")
    
    if not usuario.nome:
        raise HTTPException(status_code=400, detail="Nome do usuário não pode ser vazio!")
    
    if not usuario.email:
        raise HTTPException(status_code=400, detail="Email do usuário não pode ser vazio!")
    
    if not usuario.idade:
        raise HTTPException(status_code=400, detail="Idade do usuário não pode ser vazio!")
    
    if usuario.idade < 12:
        raise HTTPException(status_code=400, detail="Usuário não pode ter idade menor que 12 anos!")
    
    usuario_existente.nome = usuario.nome # type: ignore
    usuario_existente.email = usuario.email # type: ignore
    usuario_existente.idade = usuario.idade # type: ignore
    usuario_existente.ativo = usuario.ativo # type: ignore

    db.commit()
    db.refresh(usuario_existente)

    return {"message": f"Usuario {usuario_existente.nome} alterado com sucesso!"}
 
#DELETE - REMOVER USUARIO
#Retornar erro 404 se o usuário não existir
@app.delete("/deletar_usuario/{id}", status_code=204)
def deletar_usuario(id:int, db: Session = Depends(get_db)):
    usuario = db.query(UsuarioDB).filter(UsuarioDB.id == id).first()

    if not usuario:
        raise HTTPException(status_code=404, detail="Usuário não encontrado!")
    
    db.delete(usuario)
    db.commit()

    return
from fastapi import FastAPI,UploadFile,File,Form,HTTPException,Response
import io
from PIL import Image
from fastapi.responses import FileResponse

media_types={
        "JPEG":"image/jpeg",
        "PNG":"image/png",
        "WEBP":"image/webp"
    }


app=FastAPI()

@app.get("/")
def home():
        return FileResponse("index.html")

async def validate_image(image:UploadFile):
     
     MAX_FILE_SIZE=5*1024*1024  # 5 MB
     image_bytes=await image.read(MAX_FILE_SIZE+1) #read only the permitted amount plus one bYte n load  to memory


    #check file size
     if len(image_bytes)>MAX_FILE_SIZE:
             raise HTTPException(
                 status_code=413,
                 detail="Image file is too large.Maximum size is 5 MB."
             )

     
     #convert bytes into file like object in memory
     image_data=io.BytesIO(image_bytes)

     try:
            
        #open and validate the image   pillow
            img=Image.open(image_data)

        #validate actual image format
            allowed_formats={"JPEG","PNG","WEBP"}
            if img.format not in allowed_formats:
                            raise HTTPException(
                             status_code=400,
                             detail="Only JPEG,PNG  and WEBP are allowed. "
                            )

        #check original picture pixel count
            MAX_PIXEL=20_000_000  # 20 million pixels
            
            pixel_count=img.width*img.height
            if pixel_count > MAX_PIXEL:
                        raise HTTPException(
                            status_code=413,
                            detail="Image dimensions are too large."
                        )
            
            #decode only after validation
            
            img.load()

     
     except Image.DecompressionBombError:
                    raise HTTPException(
                          status_code=413,
                          detail="Image dimensions are too large. "
                     )
                
     except OSError:
                raise HTTPException(
                        status_code=400,
                        detail="Invalid or corrupted image."
                    )

     #return the validated Pillow Image object
     return img
                
                


#endpoint for resize
     
@app.post("/resize")
async def resize_image(
    image:UploadFile=File(...),
    width:int=Form(...),
    height:int=Form(...)
):  
    #set max dimension
    MAX_DIMENSION=5000
    
    #validate requested dimensions
    if width <=0 or height <=0 or width >MAX_DIMENSION or height>MAX_DIMENSION:
            raise HTTPException(
                status_code=400 ,
                detail="Width and height must be between 1 and 5000 ."
            )

    #calling the funct
    img=await validate_image(image)

    #resize image
    resize_img=img.resize((width,height))

    #creatw an empty buffer
    output=io.BytesIO()

    #save resized image in it
    resize_img.save(output,format=img.format)

    resized_image_bytes=output.getvalue()   #getvalue() retrives the complete image data as bytes

    
    media_type=media_types[img.format]
    return Response(
        content=resized_image_bytes,
        media_type=media_type
    )



#endpoint for compress

@app.post("/compress")
async def compress_image(
        image:UploadFile=File(...),
        quality:int=Form(...)
):
        #validate quality
        if quality<1 or quality >95:
                raise HTTPException(
                        status_code=400 ,
                        detail="Quality must be between 1 and 95 ."
                )
        #validate and open uploaded image
        img=await validate_image(image)

        #create an empty buffer
        output=io.BytesIO()

        #save using format-specific compression
        if img.format in {"JPEG","WEBP"}:
                img.save(
                        output,
                        format=img.format,quality=quality
                )

        elif img.format=="PNG":
                img.save(output,format=img.format,optimize=True)

        #get compressed image bytes
        compress_bytes=output.getvalue()

        #determine media type
        media_type=media_types[img.format]
        
        #return compressed image
        return Response(
                content=compress_bytes,
                media_type=media_type
        )




# #endpoint for converting formats
@app.post("/convert")
async def convert_image(
        image:UploadFile=File(...),
        target_format:str=Form(...)
):

        #normalize  
        target_format=target_format.upper()

        if target_format=="JPG":
                target_format="JPEG"   #because Pillow identifies JPEG formaty using JPEG

        #and validate format

        if target_format not in{"JPEG","PNG","WEBP"}:
                raise HTTPException(
                        status_code=400,
                        detail="Supported formats are JPEG,PNG and WEBP."
                )

        #open n validate uploaded image
        img=await validate_image(image)

        #Handle CMYK image
        if img.mode=="CMYK":
                img=img.convert("RGB")

         #transparency handle when converting to JPEG
        if target_format=="JPEG" and img.mode !="RGB":
                img=img.convert("RGBA")

                background=Image.new(
                        "RGB",
                        img.size,
                        (255,255,255)
                )

                background.paste(
                        img,mask=img.getchannel("A")
                )
                img=background

        #create an empty buffer
        output=io.BytesIO()

        #save in the target format
        img.save(output,format=target_format)

        #extract converted image bytes 
        converted_bytes=output.getvalue()
        #Get target media type
        media_type=media_types[target_format]

        #Return converted image
        return Response(
                        content=converted_bytes,
                        media_type=media_type
                )

